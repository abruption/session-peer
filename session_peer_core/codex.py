
# --------------------------------------------------------------------------
# Codex discovery, home ownership, queue submission and wake.
# --------------------------------------------------------------------------


MAX_CODEX_CONFIG_BYTES = 1024 * 1024
CODEX_SOURCE_MAX_ROWS = 20000


def codex_storage_refused(reason: str) -> CcPeerError:
    # Never reflect configuration contents, environment values or paths here.
    return CcPeerError(
        "Cannot establish the selected Codex SQLite storage: " + reason +
        "; nothing submitted. Relocated storage is not supported by session-peer.",
        {"status": "refused", "submitted": False, "consumptionConfirmed": False,
         "retryAllowed": False, "reason": reason})


def _check_codex_discovery_storage(root: Path, *, include_ordinary_preferences: bool) -> None:
    """Metadata-only discovery cannot verify the selected native loader.

    Public listing conservatively checks ordinary macOS preferences without
    launching a version child. A send dry-run can reuse its already established
    preference policy privately; it must not run a second version query here.
    """
    try:
        check_codex_storage(root, include_ordinary_preferences=include_ordinary_preferences)
    except CcPeerError as exc:
        reason = exc.details.get("reason")
        if (sys.platform == "darwin" and include_ordinary_preferences and
                reason in ("sqlite_home_managed_configuration", "storage_config_unverifiable")):
            cause = ("macOS preference values contain an unsupported sqlite_home setting. "
                     if reason == "sqlite_home_managed_configuration" else
                     "A known storage configuration layer could not be classified; "
                     "this need not originate in preferences. ")
            raise CcPeerError(
                "Cannot establish the selected Codex SQLite storage: " + reason + ". " + cause +
                "This discovery step performs no additional native version query. Standalone metadata-only "
                "listing checks ordinary as well as forced com.openai.codex preferences without querying "
                "Codex; it can conservatively refuse values ignored by a 0.162.1 configuration. "
                "Ask the operator to review known configuration layers, including effective com.openai.codex "
                "config_toml_base64 and requirements_toml_base64 preferences, and ensure the intended home and storage. "
                "--codex-home alone does not resolve "
                "global preferences. Do not automatically remove preferences or switch databases. Nothing submitted.",
                dict(exc.details)) from exc
        raise


def _codex_config_tokens(text: str) -> list[tuple[str, str]]:
    """Bounded lexical classification, NOT a general TOML parser.

    Retain key spelling, including quoted keys, while ignoring comments and
    string contents as possible assignments. Unclassifiable syntax fails closed.
    Native Codex remains responsible for full TOML/schema validation.
    """
    tokens = []
    index = 0
    while index < len(text):
        char = text[index]
        if char in " \t\r":
            index += 1
        elif char == "\n":
            tokens.append(("newline", char))
            index += 1
        elif char == "#":
            end = text.find("\n", index)
            index = len(text) if end < 0 else end
        elif char in "\"'":
            start = index
            quote = char * (3 if text.startswith(char * 3, index) else 1)
            index += len(quote)
            while index < len(text):
                if text.startswith(quote, index):
                    index += len(quote)
                    # TOML multiline endings can include one/two literal quotes.
                    if len(quote) == 3:
                        for _ in range(2):
                            if index < len(text) and text[index] == char:
                                index += 1
                    tokens.append(("string", text[start:index]))
                    break
                if len(quote) == 1 and text[index] in "\r\n":
                    raise ValueError("unterminated configuration string")
                if char == '"' and text[index] == "\\":
                    index += 2
                else:
                    index += 1
            else:
                raise ValueError("unterminated configuration string")
        elif char in "[]=.{},":
            tokens.append((char, char))
            index += 1
        else:
            start = index
            while index < len(text) and text[index] not in " \t\r\n#\"'[]=.{},":
                if ord(text[index]) < 32 or ord(text[index]) == 127:
                    raise ValueError("invalid configuration character")
                index += 1
            tokens.append(("bare", text[start:index]))
    return tokens


def _codex_config_key(tokens: list[tuple[str, str]]) -> list[str]:
    keys = []
    for index, (kind, value) in enumerate(tokens):
        if index % 2:
            if kind != ".":
                raise ValueError("unclassifiable configuration key")
            continue
        if kind == "string" and value.startswith("'") and not value.startswith("'''"):
            key = value[1:-1]
        elif kind == "string" and value.startswith('"') and not value.startswith('"""'):
            # JSON's basic string escapes match TOML's key escapes, except \U.
            def unicode_escape(match):
                number = int(match.group(1), 16)
                if number > 0x10ffff or 0xd800 <= number <= 0xdfff:
                    raise ValueError("invalid configuration key escape")
                return chr(number)
            converted = re.sub(r"(?<!\\)\\U([0-9a-fA-F]{8})", unicode_escape, value)
            key = json.loads(converted)
        elif kind == "bare" and re.fullmatch(r"[A-Za-z0-9_-]+", value):
            key = value
        else:
            raise ValueError("unclassifiable configuration key")
        if any(ord(char) < 32 or ord(char) == 127 for char in key):
            raise ValueError("invalid configuration key")
        key.encode("utf-8", errors="strict")
        keys.append(key)
    if not tokens or len(tokens) % 2 == 0:
        raise ValueError("unclassifiable configuration key")
    return keys


def _codex_config_has_storage(text: str, root_key: str = "sqlite_home") -> bool:
    table = []
    statement = []
    brackets = []
    for kind, value in _codex_config_tokens(text) + [("newline", "\n")]:
        if kind == "newline" and not brackets:
            if not statement:
                continue
            if statement[0][0] == "[":
                count = 2 if len(statement) > 1 and statement[1][0] == "[" else 1
                if [item[0] for item in statement[-count:]] != ["]"] * count:
                    raise ValueError("unclassifiable configuration table")
                table = _codex_config_key(statement[count:-count])
                if table[0] == root_key:
                    return True
            else:
                split = next((i for i, token in enumerate(statement) if token[0] == "="), -1)
                if split <= 0 or split == len(statement) - 1:
                    raise ValueError("unclassifiable configuration assignment")
                key = _codex_config_key(statement[:split])
                if not table and key[0] == root_key:
                    return True
            statement = []
            continue
        if kind in ("[", "{"):
            brackets.append(kind)
        elif kind in ("]", "}"):
            if not brackets or brackets.pop() != {"]": "[", "}": "{"}[kind]:
                raise ValueError("unbalanced configuration brackets")
        if kind != "newline":
            statement.append((kind, value))
    if brackets or statement:
        raise ValueError("unterminated configuration value")
    return False


def _read_codex_config_bytes(path: Path, unreadable: str = "storage_config_unreadable") -> bytes | None:
    """Return one bounded regular file, None when absent, or refuse.

    The file is pinned by device/inode and size/mtime across the read so a
    concurrent replacement fails closed instead of being half-classified.
    """
    try:
        before = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as exc:
        raise codex_storage_refused(unreadable) from exc
    descriptor = None
    try:
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_CODEX_CONFIG_BYTES:
            raise ValueError("unbounded configuration file")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
        if not IS_WINDOWS:
            flags |= getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        if ((opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
                or not stat.S_ISREG(opened.st_mode)):
            raise ValueError("configuration file replaced")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = None
            data = stream.read(MAX_CODEX_CONFIG_BYTES + 1)
            after = os.fstat(stream.fileno())
        current = path.lstat()
        snapshot = lambda record: (record.st_dev, record.st_ino, record.st_size, record.st_mtime_ns)
        if (len(data) > MAX_CODEX_CONFIG_BYTES or snapshot(before) != snapshot(after)
                or snapshot(current) != snapshot(after)):
            raise ValueError("configuration file changed or exceeded limit")
        return data
    except (OSError, ValueError) as exc:
        raise codex_storage_refused("storage_config_unverifiable") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)


def _codex_config_text_has_storage(data: bytes) -> bool:
    try:
        return _codex_config_has_storage(data.decode("utf-8", errors="strict"))
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise codex_storage_refused("storage_config_unverifiable") from exc


def _refuse_configured_storage(path: Path, reason: str) -> None:
    data = _read_codex_config_bytes(path)
    if data is not None and _codex_config_text_has_storage(data):
        raise codex_storage_refused(reason)


def codex_windows_program_data() -> str:
    """Native Known Folder lookup; never trust the ProgramData environment."""
    import ctypes
    class GUID(ctypes.Structure):
        _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16),
                    ("Data3", ctypes.c_uint16), ("Data4", ctypes.c_ubyte * 8)]
    pointer = ctypes.c_void_p()
    free = None
    lookup_succeeded = False
    try:
        shell = ctypes.WinDLL("shell32", use_last_error=True)
        ole = ctypes.WinDLL("ole32", use_last_error=True)
        lookup = shell.SHGetKnownFolderPath
        lookup.argtypes = [ctypes.POINTER(GUID), ctypes.c_uint32, ctypes.c_void_p,
                           ctypes.POINTER(ctypes.c_void_p)]
        lookup.restype = ctypes.c_int32
        free = ole.CoTaskMemFree
        free.argtypes = [ctypes.c_void_p]
        free.restype = None
        identifier = GUID(0x62AB5D82, 0xFDC1, 0x4DC3,
                          (ctypes.c_ubyte * 8)(0xA9, 0xDD, 0x07, 0x0D, 0x1D, 0x49, 0x5D, 0x97))
        if lookup(ctypes.byref(identifier), 0, None, ctypes.byref(pointer)) != 0 or not pointer.value:
            return r"C:\ProgramData"
        lookup_succeeded = True
        # Windows WCHAR is UTF-16, independently of the host's wchar_t width.
        units = ctypes.cast(pointer, ctypes.POINTER(ctypes.c_uint16))
        encoded = bytearray()
        for index in range(32768):
            unit = units[index]
            if unit == 0:
                # Match native OsString::from_wide without substituting another
                # directory when a Windows path contains an unpaired surrogate.
                value = encoded.decode("utf-16-le", errors="surrogatepass")
                import ntpath
                if not value or not ntpath.splitdrive(value)[0] or not ntpath.isabs(value):
                    raise ValueError("invalid native directory")
                return value
            encoded.extend(unit.to_bytes(2, "little"))
        raise ValueError("unbounded native directory")
    except (AttributeError, OSError, ValueError, UnicodeError) as exc:
        if lookup_succeeded:
            raise codex_storage_refused("storage_config_unverifiable") from exc
    finally:
        if pointer.value and free is not None:
            free(pointer)
    return r"C:\ProgramData"


def codex_system_config_paths() -> list[Path]:
    """System config and requirements layers that native Codex 0.162.1 reads.

    Requirements (exact `sqlite_home`) outrank every config layer. Unix still
    loads the legacy managed_config.toml as requirements.
    """
    if IS_WINDOWS:
        base = Path(codex_windows_program_data()) / "OpenAI" / "Codex"
        return [base / "config.toml", base / "requirements.toml"]
    base = Path("/etc/codex")
    return [base / "config.toml", base / "managed_config.toml", base / "requirements.toml"]


CODEX_MANAGED_PREFERENCES_DOMAIN = "com.openai.codex"
CODEX_MANAGED_PREFERENCES_KEYS = ("config_toml_base64", "requirements_toml_base64")


def codex_managed_preference_values(*, forced_only: bool = True) -> list[str]:
    """Read native preferences, releasing owned CF values.

    Codex 0.162.1 accepts only forced values. The supported wake version,
    0.154.0, used CopyAppValue without that gate, including ordinary values.
    """
    if sys.platform != "darwin":
        return []
    import ctypes
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    def api(name, args, result):
        function = getattr(cf, name)
        function.argtypes, function.restype = args, result
        return function
    ptr = ctypes.c_void_p
    create = api("CFStringCreateWithCString", [ptr, ctypes.c_char_p, ctypes.c_uint32], ptr)
    release = api("CFRelease", [ptr], None)
    sync = api("CFPreferencesAppSynchronize", [ptr], ctypes.c_ubyte)
    forced = api("CFPreferencesAppValueIsForced", [ptr, ptr], ctypes.c_ubyte)
    copy = api("CFPreferencesCopyAppValue", [ptr, ptr], ptr)
    type_id = api("CFGetTypeID", [ptr], ctypes.c_ulong)
    string_type = api("CFStringGetTypeID", [], ctypes.c_ulong)
    extract = api("CFStringGetCString", [ptr, ptr, ctypes.c_long, ctypes.c_uint32], ctypes.c_ubyte)
    owned = []
    try:
        domain = create(None, CODEX_MANAGED_PREFERENCES_DOMAIN.encode("ascii"), 0x08000100)
        if not domain:
            raise ValueError("missing domain")
        owned.append(domain)
        if not sync(domain):
            raise ValueError("preference synchronization failed")
        values = []
        for name in CODEX_MANAGED_PREFERENCES_KEYS:
            key = create(None, name.encode("ascii"), 0x08000100)
            if not key:
                raise ValueError("missing key")
            owned.append(key)
            if forced_only and not forced(key, domain):
                continue
            value = copy(key, domain)
            if not value:
                continue
            try:
                if forced_only and not forced(key, domain):
                    continue
                if type_id(value) != string_type():
                    raise ValueError("non-string preference")
                buffer = ctypes.create_string_buffer(MAX_CODEX_CONFIG_BYTES * 2 + 1)
                if not extract(value, buffer, len(buffer), 0x08000100):
                    raise ValueError("unbounded preference")
                values.append(buffer.value.decode("utf-8", errors="strict"))
            finally:
                release(value)
        return values
    finally:
        for value in reversed(owned):
            release(value)


def _refuse_managed_preference_storage(*, include_ordinary_preferences: bool = False) -> None:
    try:
        values = (codex_managed_preference_values(forced_only=False) if include_ordinary_preferences
                  else codex_managed_preference_values())
        for encoded in values:
            if not isinstance(encoded, str) or len(encoded) > MAX_CODEX_CONFIG_BYTES * 2:
                raise ValueError("unbounded preference")
            decoded = base64.b64decode(encoded.strip(), validate=True)
            if len(decoded) > MAX_CODEX_CONFIG_BYTES:
                raise ValueError("unbounded preference")
            if _codex_config_text_has_storage(decoded):
                raise codex_storage_refused("sqlite_home_managed_configuration")
    except CcPeerError:
        raise
    except (AttributeError, OSError, ValueError, TypeError, OverflowError, UnicodeError) as exc:
        raise codex_storage_refused("storage_config_unverifiable") from exc


def codex_physical_cwd(cwd: Path) -> Path:
    """The existing directory chdir will reach, not its lexical alias."""
    try:
        physical = Path(cwd).resolve(strict=True)
        if not physical.is_dir():
            raise ValueError("not a directory")
        return physical
    except (OSError, RuntimeError, ValueError) as exc:
        raise codex_storage_refused("storage_config_unverifiable") from exc


def codex_project_config_paths(cwd: Path, *, root: Path | None = None,
                               include_ordinary_preferences: bool = False) -> list[Path]:
    """Native cwd/tree/repo project layers for a process started in `cwd`.

    Default markers stop at the closest .git root; without a marker only cwd
    applies. A custom marker in any known layer retains a conservative superset.
    """
    return _codex_project_config_paths_from(codex_physical_cwd(cwd), root=root,
        include_ordinary_preferences=include_ordinary_preferences)


def _codex_project_config_paths_from(base: Path, *, root: Path | None = None,
                                     include_ordinary_preferences: bool = False) -> list[Path]:
    """Apply the same marker boundary to an already selected spelling."""
    directories = (base, *base.parents)
    if len(directories) > 256:
        raise codex_storage_refused("storage_config_unverifiable")
    candidates = [directory / ".codex" / "config.toml" for directory in directories]
    selected = root or Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    known = [selected / "config.toml", *codex_system_config_paths()]
    custom = False
    for path in known:
        data = _read_codex_config_bytes(path)
        if data is not None:
            try:
                custom |= _codex_config_has_storage(data.decode("utf-8", errors="strict"), "project_root_markers")
            except (ValueError, UnicodeError) as exc:
                raise codex_storage_refused("storage_config_unverifiable") from exc
    try:
        values = (codex_managed_preference_values(forced_only=False) if include_ordinary_preferences
                  else codex_managed_preference_values())
        for encoded in values:
            if not isinstance(encoded, str) or len(encoded) > MAX_CODEX_CONFIG_BYTES * 2:
                raise ValueError("unbounded preference")
            data = base64.b64decode(encoded.strip(), validate=True)
            if len(data) > MAX_CODEX_CONFIG_BYTES:
                raise ValueError("unbounded preference")
            custom |= _codex_config_has_storage(data.decode("utf-8", errors="strict"), "project_root_markers")
    except (AttributeError, OSError, ValueError, TypeError, UnicodeError) as exc:
        raise codex_storage_refused("storage_config_unverifiable") from exc
    if custom:
        return candidates
    for index, directory in enumerate(directories):
        try:
            marker = directory / ".git"
            info = marker.lstat()
            if stat.S_ISLNK(info.st_mode):
                raise codex_storage_refused("storage_config_unverifiable")
            head_present = False
            if stat.S_ISDIR(info.st_mode):
                try:
                    (marker / "HEAD").stat()
                    head_present = True
                except (FileNotFoundError, NotADirectoryError):
                    pass
            # Native accepts any existing non-directory marker by metadata;
            # never open FIFO/device markers or silently scan less than native.
            if not stat.S_ISDIR(info.st_mode) or head_present:
                return candidates[:index + 1]
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError as exc:
            raise codex_storage_refused("storage_config_unverifiable") from exc
    return candidates[:1]


def check_codex_storage(root: Path, *, cwd: Path | None = None,
                        include_ordinary_preferences: bool = False) -> None:
    """Refuse known storage relocation before any effect.

    Covered native layers (codex-cli 0.162.1, rust-v0.162.1 092d3acd): an
    inherited CODEX_SQLITE_HOME, this home's config, system config and
    requirements, macOS managed profiles and, when `cwd` is given, the
    project layers of a process started there. Passing is not an attestation
    of effective storage: package defaults, enterprise cloud bundles and a
    running shared app-server daemon (whose QueueStore keeps the database
    chosen at its startup, while config/read rereads current disk layers) are
    not inspected. Message bodies, accounts and transcripts are never read.
    Version-selected queue paths additionally check ordinary macOS values
    when the reviewed 0.162.1 forced-only loader has not been established.
    """
    for name, value in os.environ.items():
        match = name.upper() == "CODEX_SQLITE_HOME" if IS_WINDOWS else name == "CODEX_SQLITE_HOME"
        if match and value.strip():
            raise codex_storage_refused("sqlite_environment_override")
    _refuse_configured_storage(root / "config.toml", "sqlite_home_configuration")
    for path in codex_system_config_paths():
        _refuse_configured_storage(path, "sqlite_home_system_configuration")
    _refuse_managed_preference_storage(include_ordinary_preferences=include_ordinary_preferences)
    if cwd is not None:
        _refuse_codex_project_paths(root, codex_project_config_paths(cwd, root=root,
            include_ordinary_preferences=include_ordinary_preferences))


def _refuse_codex_project_paths(root: Path, paths: list[Path]) -> None:
    try:
        selected_home = os.path.normcase(str(root.resolve()))
        seen = set()
        for path in paths:
            project_home = os.path.normcase(str(path.parent.resolve()))
            if project_home != selected_home and project_home not in seen:
                seen.add(project_home)
                _refuse_configured_storage(path, "sqlite_home_project_configuration")
    except (OSError, RuntimeError, ValueError) as exc:
        raise codex_storage_refused("storage_config_unverifiable") from exc


def codex_process_environment(root: Path, native_home: str | None = None, *,
                              cwd: Path | None = None, include_ordinary_preferences: bool = False) -> dict:
    check_codex_storage(root, cwd=cwd, include_ordinary_preferences=include_ordinary_preferences)
    env = {name: value for name, value in os.environ.items()
           if (name.upper() if IS_WINDOWS else name) not in ("CODEX_HOME", "CODEX_SQLITE_HOME")}
    env["CODEX_HOME"] = native_home or str(root)
    if cwd is not None and not IS_WINDOWS:
        # Keep a shell-style PWD consistent with the inspected project layers.
        env["PWD"] = str(codex_physical_cwd(cwd))
    return env


def codex_preferences_for_version(version: str | None) -> bool:
    """Unknown loader semantics conservatively include ordinary preferences.

    Only the exact reviewed 0.162.1 loader is known to require forced values;
    do not infer the same semantics for an older, future or vendor build.
    """
    return version != "codex-cli 0.162.1"


def codex_queue_preference_policy(executable: str, root: Path, queue_cwd: Path,
                                   native_home: str | None = None) -> bool:
    """One bounded, diagnostic-only macOS version query for this queue plan.

    Reuse the owned-process primitive (1 MiB stdout/64 KiB stderr caps), with
    three seconds for the query and two for cleanup. Unrecognized/unavailable
    output selects a conservative preference scan, not a version refusal.
    Output and diagnostics are never reflected. The helper is called only
    after the generated runtime has loaded all of its source segments.
    """
    if sys.platform != "darwin":
        return False
    env = codex_process_environment(root, native_home, cwd=queue_cwd)
    now = time.monotonic()
    done = handoff_stream_child([executable, "--version"], b"", now + 3, now + 5,
                                time.monotonic, env=env, cwd=queue_cwd)
    if done.interrupted:
        raise KeyboardInterrupt
    if done.cleanup_failed or done.spawned is None:
        raise codex_storage_refused("storage_config_unverifiable")
    version = None
    if not done.reason and done.returncode == 0 and not done.stdout_overflow and len(done.stdout) <= 4096:
        try:
            version = done.stdout.decode("utf-8", errors="strict").strip()
        except UnicodeError:
            pass
    return codex_preferences_for_version(version)


def _codex_thread_directory(root: Path, thread_id: str) -> Path | None:
    """The saved thread directory (metadata only), or None when it has none.

    The consuming writer normally started there, so its project layers can
    have selected storage that differs from the inspected home. Unreadable or
    malformed metadata refuses; a missing row or a directory that no longer
    exists has no layers to inspect.
    """
    try:
        with contextlib.closing(sqlite3.connect((root / "state_5.sqlite").as_uri() + "?mode=ro",
                                                uri=True, timeout=3)) as conn:
            conn.execute("PRAGMA query_only=ON")
            row = conn.execute("SELECT cwd FROM threads WHERE id=?", (thread_id,)).fetchone()
    except sqlite3.Error as exc:
        raise codex_storage_refused("consumer_directory_unverifiable") from exc
    if row is None or row[0] is None or row[0] == "":
        return None
    if not isinstance(row[0], str) or "\0" in row[0] or not Path(row[0]).is_absolute():
        raise codex_storage_refused("consumer_directory_unverifiable")
    path = Path(row[0])
    try:
        return path if stat.S_ISDIR(path.stat().st_mode) else None
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as exc:
        raise codex_storage_refused("consumer_directory_unverifiable") from exc


def codex_thread_cwd(root: Path, thread_id: str) -> Path | None:
    path = _codex_thread_directory(root, thread_id)
    return None if path is None else codex_physical_cwd(path)


def check_codex_consumer_storage(root: Path, thread_id: str, *, native_home: str | None = None,
                                 include_ordinary_preferences: bool = False) -> None:
    if native_home and not IS_WINDOWS:
        # A translated Windows receiver has Windows cwd metadata. POSIX
        # paths cannot inspect its configuration; preserve the explicitly
        # unverified legacy route rather than classifying that cwd as invalid.
        return
    saved = _codex_thread_directory(root, thread_id)
    if saved is not None:
        cwd = codex_physical_cwd(saved)
        check_codex_storage(root, cwd=cwd, include_ordinary_preferences=include_ordinary_preferences)
        lexical = Path(os.path.abspath(saved))
        if lexical != cwd:
            # A running consumer may have selected explicit lexical layers;
            # check both spellings with native-style boundaries, not every
            # lexical ancestor. This can conservatively over-refuse an alias.
            _refuse_codex_project_paths(root, _codex_project_config_paths_from(lexical, root=root,
                include_ordinary_preferences=include_ordinary_preferences))


def codex_queue_cwd(root: Path, native_home: str | None) -> Path:
    """Working directory whose project config layers the queue process loads.

    Native queue resolves project layers from its own working directory, so
    pin it to the inspected home. A translated native home (WSL relay receiver
    to native Windows) keeps the inherited directory. Storage verification is
    NOT supported for that path: this POSIX process cannot see the Windows
    home spelling, case rules, environment, or system/managed/project layers,
    so only POSIX-visible layers are checked and the submission contract is
    otherwise unchanged.
    """
    return Path(os.getcwd()) if native_home else codex_physical_cwd(root)


def codex_queue_storage_preflight(args: argparse.Namespace, root: Path, thread_id: str) -> Path:
    """Initial home, cwd and consumer checks for the selected queue plan.

    This helper starts no child. Ordinary macOS callers subsequently run the
    bounded version query and apply its preference policy, including during
    dry-run; dry-run never submits a queue item. Real submission repeats the
    version-selected checks before its effect. Wake runs this initial guard
    before reserving a budget, but later changes can still refuse after a
    reservation. These checks do not remove the configuration-read time gap.
    Returns the physical queue cwd (except the unverified translated route).
    """
    queue_cwd = codex_queue_cwd(root, getattr(args, "codex_native_home", None))
    include_ordinary_preferences = bool(getattr(args, "wake", False))
    check_codex_storage(root, cwd=queue_cwd, include_ordinary_preferences=include_ordinary_preferences)
    check_codex_consumer_storage(root, thread_id, native_home=getattr(args, "codex_native_home", None),
                                 include_ordinary_preferences=include_ordinary_preferences)
    return queue_cwd


def codex_home(args: argparse.Namespace) -> Path:
    return Path(getattr(args, "codex_home", None) or os.environ.get("CODEX_HOME")
                or Path.home() / ".codex").expanduser().resolve()


def configured_codex_home_paths() -> list[Path]:
    """Parse only explicitly configured candidates; never enumerate the disk."""
    configured = os.environ.get("SESSION_PEER_CODEX_HOMES")
    if configured is None:
        return []
    try:
        paths = json.loads(configured)
    except ValueError as exc:
        raise CcPeerError("SESSION_PEER_CODEX_HOMES must be a JSON array of absolute home paths; "
                          "fix it or select --codex-home explicitly") from exc
    if not isinstance(paths, list) or any(not isinstance(p, str) or not p.strip() for p in paths):
        raise CcPeerError("SESSION_PEER_CODEX_HOMES must be a JSON array of non-empty absolute home paths; "
                          "fix it or select --codex-home explicitly")
    result = [Path(value).expanduser() for value in paths]
    if any(not path.is_absolute() for path in result):
        raise CcPeerError("SESSION_PEER_CODEX_HOMES paths must be absolute (or start with ~/); "
                          "fix it or select --codex-home explicitly")
    return result


def codex_listing_candidates(args: argparse.Namespace) -> tuple[list[dict], list[dict]]:
    """Best-effort listing inventory. Send's strict inventory remains separate."""
    homes: dict[str, dict] = {}
    errors = []

    def add(path: Path, source: str, required: bool) -> None:
        try:
            canonical = str(path.expanduser().resolve())
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append({"source": source, "path": str(path), "code": "home_resolution_failed", "error": str(exc)})
            return
        if canonical not in homes:
            homes[canonical] = {"codexHome": canonical,
                                "stateDb": str(Path(canonical) / "state_5.sqlite"),
                                "sources": [], "required": False}
        item = homes[canonical]
        if source not in item["sources"]:
            item["sources"].append(source)
        item["required"] |= required

    explicit = getattr(args, "codex_home", None)
    if explicit:
        add(Path(explicit), "argument", True)
        return list(homes.values()), errors
    add(Path.home() / ".codex", "default", False)
    if os.environ.get("CODEX_HOME"):
        add(Path(os.environ["CODEX_HOME"]), "environment", True)
    if sys.platform == "darwin":
        accounts = Path.home() / "Library/Application Support/orca/codex-accounts"
        try:
            entries = sorted(accounts.iterdir())
        except FileNotFoundError:
            entries = []
        except OSError as exc:
            entries = []
            errors.append({"source": "orca", "path": str(accounts),
                           "code": "candidate_enumeration_failed", "error": str(exc)})
        for account in entries:
            add(account / "home", "orca", False)
    try:
        for path in configured_codex_home_paths():
            add(path, "configured", True)
    except (CcPeerError, OSError, RuntimeError, ValueError) as exc:
        errors.append({"source": "configured", "code": "invalid_home_configuration", "error": str(exc)})
    return list(homes.values()), errors


def collect_codex_listing(args: argparse.Namespace) -> dict:
    homes, errors = codex_listing_candidates(args)
    source_limit = getattr(args, "codex_source_limit", None)
    # One extra row is an overflow sentinel, not a smaller inventory snapshot.
    retained = None if source_limit is None else source_limit + 1
    order = lambda row: (-row["updatedAt"], row["codexHome"], row["id"])
    sessions = []
    diagnostics = []
    # Listing remains metadata-only: no executable/version query, even when
    # --codex-bin is supplied. Never trust a caller's private send-policy flag.
    include_ordinary_preferences = sys.platform == "darwin"
    for candidate in homes:
        item = {key: value for key, value in candidate.items() if key != "required"}
        db = Path(item["stateDb"])
        try:
            _check_codex_discovery_storage(Path(item["codexHome"]),
                include_ordinary_preferences=include_ordinary_preferences)
            try:
                mode = db.stat().st_mode
            except (FileNotFoundError, NotADirectoryError):
                if candidate["required"]:
                    item.update(status="error", code="state_db_missing", error=f"Codex state DB not found at {db}")
                else:
                    item.update(status="absent", code="state_db_absent")
                diagnostics.append(item)
                continue
            if not stat.S_ISREG(mode):
                item.update(status="error", code="state_db_not_regular", error=f"Codex state DB is not a regular file: {db}")
                diagnostics.append(item)
                continue
            home_args = argparse.Namespace(**vars(args))
            home_args.codex_home = item["codexHome"]
            home_args._codex_discovery_include_ordinary_preferences = include_ordinary_preferences
            rows = discover_codex(home_args)
            if any(not isinstance(row["updatedAt"], (int, float)) or
                   not isinstance(row["id"], str) or not row["id"] for row in rows):
                raise CcPeerError("Unsupported Codex row; expected a thread ID and numeric updated_at")
            if retained is None:
                sessions.extend(rows)
            else:
                # Both inputs are sorted. Never accumulate K rows per home:
                # peak retained Python row objects remain O(K), not O(homes*K).
                sessions = list(itertools.islice(heapq.merge(sessions, rows, key=order), retained))
            item.update(status="ok", sessionCount=len(rows))
            if retained is not None:
                item["truncated"] = len(rows) > source_limit
        except PermissionError as exc:
            item.update(status="error", code="permission_denied", error=str(exc))
        except (CcPeerError, OSError, RuntimeError, ValueError) as exc:
            item.update(status="error", code="state_db_read_failed", error=str(exc))
        diagnostics.append(item)
    failed = bool(errors) or any(item["status"] == "error" for item in diagnostics)
    status = "error" if failed else ("ok" if any(item["status"] == "ok" for item in diagnostics) else "not_installed")
    discovery = {"status": status, "homes": diagnostics}
    if retained is not None:
        discovery["truncated"] = len(sessions) > source_limit
    if errors:
        discovery["errors"] = errors
    if failed:
        discovery["error"] = "Codex home discovery is incomplete; inspect homes and errors"
    sessions.sort(key=order)
    result = {"sessions": sessions, "discovery": discovery}
    if len(homes) == 1 and not errors:
        result["codexHome"] = homes[0]["codexHome"]
    return result


def known_codex_homes(selected: Path) -> list[Path]:
    """Bounded destination-side inventory, not process/liveness detection.

    Only existing default/Orca DBs are auto-discovered. Configured additional
    homes must not be silently skipped if their DB is missing. Do not use glob:
    some Python versions suppress scanning errors that should fail closed.
    """
    homes = [selected]

    def add_existing(home: Path) -> None:
        try:
            mode = (home / "state_5.sqlite").stat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            return
        if not stat.S_ISREG(mode):
            raise CcPeerError(f"Codex state DB is not a regular file in {home}; select --codex-home explicitly")
        homes.append(home.resolve())

    try:
        add_existing(Path.home() / ".codex")
        if sys.platform == "darwin":
            accounts = Path.home() / "Library/Application Support/orca/codex-accounts"
            try:
                entries = sorted(accounts.iterdir())
            except FileNotFoundError:
                entries = []
            for account in entries:
                add_existing(account / "home")

        homes.extend(path.resolve() for path in configured_codex_home_paths())
    except (OSError, RuntimeError, ValueError) as exc:
        raise CcPeerError(f"Cannot inspect Codex homes: {exc}; select --codex-home explicitly") from exc
    return list(dict.fromkeys(homes))  # resolved aliases do not create ambiguity


def _codex_thread_is_saved(home: Path, thread_id: str) -> bool:
    db = home / "state_5.sqlite"
    conn = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=3)
    try:
        conn.execute("PRAGMA query_only=ON")
        return conn.execute(
            "SELECT 1 FROM threads WHERE id = ? LIMIT 1", (thread_id,)
        ).fetchone() is not None
    finally:
        conn.close()


def _codex_lock_snapshot(path: Path) -> tuple[int, int, int, int] | None:
    try:
        value = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return None
    return value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns


def _windows_probe_lock(descriptor: int) -> tuple[str, str]:
    """Probe the native byte-range lock without writing or truncating the file."""
    import ctypes
    from ctypes import wintypes
    import msvcrt

    class Overlapped(ctypes.Structure):
        _fields_ = [("internal", ctypes.c_size_t), ("internalHigh", ctypes.c_size_t),
                    ("offset", wintypes.DWORD), ("offsetHigh", wintypes.DWORD),
                    ("event", wintypes.HANDLE)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
                                 wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(Overlapped)]
    kernel.UnlockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
                                   wintypes.DWORD, ctypes.POINTER(Overlapped)]
    handle, overlap = msvcrt.get_osfhandle(descriptor), Overlapped()
    # FAIL_IMMEDIATELY | EXCLUSIVE; cover Codex's full-file lock range.
    if not kernel.LockFileEx(handle, 3, 0, 0xffffffff, 0xffffffff, ctypes.byref(overlap)):
        if ctypes.get_last_error() == 33:  # ERROR_LOCK_VIOLATION, not access denied
            return "held", "kernel_lock_held"
        return "unknown", "lock_probe_failed"
    if not kernel.UnlockFileEx(handle, 0, 0xffffffff, 0xffffffff, ctypes.byref(overlap)):
        return "unknown", "lock_probe_release_failed"
    return "free", "kernel_lock_free"


# A subprocess bounds Restart Manager inspection and works for streamed standalone
# execution too. No process arguments, credentials, shutdown or restart operations.
_WINDOWS_PROCESS_INSPECTOR = r'''
import ctypes as c
from ctypes import wintypes as w
import json, ntpath, sys

class Unique(c.Structure):
    _fields_ = [('pid', w.DWORD), ('start', w.FILETIME)]
class Process(c.Structure):
    _fields_ = [('process', Unique), ('app', w.WCHAR * 256), ('service', w.WCHAR * 64),
                ('kind', w.DWORD), ('status', w.ULONG), ('session', w.DWORD), ('restartable', w.BOOL)]
class TokenUser(c.Structure):
    _fields_ = [('sid', w.LPVOID), ('attributes', w.DWORD)]

k = c.WinDLL('kernel32', use_last_error=True)
a = c.WinDLL('advapi32', use_last_error=True)
k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k.OpenProcess.restype = w.HANDLE
k.CloseHandle.argtypes = [w.HANDLE]
k.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD)]
k.GetProcessTimes.argtypes = [w.HANDLE] + [c.POINTER(w.FILETIME)] * 4
k.LocalFree.argtypes = [w.HLOCAL]
k.LocalFree.restype = w.HLOCAL
a.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, c.POINTER(w.HANDLE)]
a.GetTokenInformation.argtypes = [w.HANDLE, c.c_int, w.LPVOID, w.DWORD, c.POINTER(w.DWORD)]
a.ConvertSidToStringSidW.argtypes = [w.LPVOID, c.POINTER(w.LPWSTR)]
a.IsTokenRestricted.argtypes = [w.HANDLE]
a.IsTokenRestricted.restype = w.BOOL

def checked(value):
    if not value: raise OSError('native process inspection failed')

def token_value(token, kind):
    value, needed = w.DWORD(), w.DWORD()
    checked(a.GetTokenInformation(token, kind, c.byref(value), c.sizeof(value), c.byref(needed)))
    return value.value

def token_sid(token, kind):
    needed = w.DWORD()
    a.GetTokenInformation(token, kind, None, 0, c.byref(needed))
    if not 0 < needed.value <= 65536: raise ValueError('invalid token info size')
    buffer = c.create_string_buffer(needed.value)
    checked(a.GetTokenInformation(token, kind, buffer, needed.value, c.byref(needed)))
    sid = c.cast(buffer, c.POINTER(TokenUser)).contents.sid
    text = w.LPWSTR()
    checked(a.ConvertSidToStringSidW(sid, c.byref(text)))
    try: return text.value
    finally: k.LocalFree(c.cast(text, w.HLOCAL))

def identity(pid, expected_start=None, include_image=False):
    handle = k.OpenProcess(0x1000, False, pid)
    checked(handle)
    try:
        creation, end, kernel, user = (w.FILETIME() for _ in range(4))
        checked(k.GetProcessTimes(handle, c.byref(creation), c.byref(end), c.byref(kernel), c.byref(user)))
        start = (creation.dwHighDateTime << 32) | creation.dwLowDateTime
        if expected_start is not None and expected_start != start: raise ValueError('pid reused')
        image, size = c.create_unicode_buffer(32768), w.DWORD(32768)
        checked(k.QueryFullProcessImageNameW(handle, 0, image, c.byref(size)))
        token = w.HANDLE()
        context = None
        checked(a.OpenProcessToken(handle, 8, c.byref(token)))
        try:
            uid = token_sid(token, 1)
            if include_image:
                if token_value(token, 29) or a.IsTokenRestricted(token):
                    raise ValueError('restricted or AppContainer token')
                context = [token_value(token, 20), token_value(token, 12), token_sid(token, 25)]
        finally: k.CloseHandle(token)
        result = {'pid': pid, 'uid': uid, 'command': ntpath.basename(image.value), 'startTime': str(start)}
        if include_image:
            result['image'] = image.value
            result['context'] = context
        return result
    finally: k.CloseHandle(handle)

def openers(path):
    rm = c.WinDLL('Rstrtmgr')
    rm.RmStartSession.argtypes = [c.POINTER(w.DWORD), w.DWORD, w.LPWSTR]
    rm.RmRegisterResources.argtypes = [w.DWORD, w.UINT, c.POINTER(w.LPCWSTR), w.UINT, c.POINTER(Unique), w.UINT, c.POINTER(w.LPCWSTR)]
    rm.RmGetList.argtypes = [w.DWORD, c.POINTER(w.UINT), c.POINTER(w.UINT), c.POINTER(Process), c.POINTER(w.DWORD)]
    rm.RmEndSession.argtypes = [w.DWORD]
    session, key = w.DWORD(), c.create_unicode_buffer(33)
    checked(rm.RmStartSession(c.byref(session), 0, key) == 0)
    try:
        files = (w.LPCWSTR * 1)(path)
        checked(rm.RmRegisterResources(session, 1, files, 0, None, 0, None) == 0)
        needed, count, reasons = w.UINT(), w.UINT(128), w.DWORD()
        rows = (Process * 128)()
        checked(rm.RmGetList(session, c.byref(needed), c.byref(count), rows, c.byref(reasons)) == 0)
        if count.value > 128: raise ValueError('too many owners')
        return [identity(row.process.pid, (row.process.start.dwHighDateTime << 32) | row.process.start.dwLowDateTime)
                for row in rows[:count.value]]
    finally: rm.RmEndSession(session)

def tcp_peer(value):
    class TcpRow(c.Structure):
        _fields_ = [(name, w.DWORD) for name in
                    ('state', 'local_addr', 'local_port', 'remote_addr', 'remote_port', 'pid')]

    import socket
    import struct
    local_port, remote_port = json.loads(value)
    endpoint = struct.unpack('=I', socket.inet_aton('127.0.0.1'))[0]
    iphlp = c.WinDLL('iphlpapi', use_last_error=True)
    get_table = iphlp.GetExtendedTcpTable
    get_table.argtypes = [w.LPVOID, c.POINTER(w.DWORD), w.BOOL, w.ULONG, c.c_int, w.ULONG]
    get_table.restype = w.DWORD
    length = w.DWORD()
    checked(get_table(None, c.byref(length), False, socket.AF_INET, 5, 0) == 122)
    for _ in range(3):
        if not 4 <= length.value <= 4 * 1024 * 1024:
            raise ValueError('TCP table size')
        buffer = c.create_string_buffer(length.value)
        status = get_table(buffer, c.byref(length), False, socket.AF_INET, 5, 0)
        if status == 122: continue
        checked(status == 0)
        count = w.DWORD.from_buffer(buffer).value
        if 4 + count * c.sizeof(TcpRow) > len(buffer):
            raise ValueError('TCP table row count')
        rows = (TcpRow * count).from_buffer(buffer, 4)
        matches = [row.pid for row in rows if row.state == 5 and row.local_addr == endpoint
                   and row.remote_addr == endpoint and socket.ntohs(row.local_port & 0xffff) == local_port
                   and socket.ntohs(row.remote_port & 0xffff) == remote_port]
        if len(matches) != 1: raise ValueError('unverified TCP peer')
        owner = identity(matches[0], include_image=True)
        current = identity(int(sys.argv[3]), include_image=True)
        if owner['uid'] != current['uid'] or owner['context'] != current['context']:
            raise ValueError('TCP peer has a different security context')
        return [owner]
    raise OSError('TCP table changed during inspection')

try:
    if sys.argv[1] == 'identity':
        result = [identity(int(sys.argv[2]))]
    elif sys.argv[1] == 'steer-tcp-peer':
        result = tcp_peer(sys.argv[2])
    else:
        result = openers(sys.argv[2])
    print(json.dumps(result))
except Exception:
    sys.exit(1)
'''


def _windows_process_inspect(mode: str, value: str, *, timeout=DETECT_TIMEOUT) -> list[dict] | None:
    try:
        if mode == "steer-tcp-peer":
            argv = [sys.executable, "-I", "-S", "-c", _WINDOWS_PROCESS_INSPECTOR,
                    mode, value, str(os.getpid())]
            env = {"SystemRoot": os.environ["SystemRoot"]}
            cwd = str(Path(sys.executable).resolve().parent)
        else:
            argv = [sys.executable, "-c", _WINDOWS_PROCESS_INSPECTOR, mode, value]
            env = cwd = None
        done = subprocess.run(
            argv, capture_output=True, encoding="utf-8", timeout=timeout, env=env, cwd=cwd,
        )
        if done.returncode or len(done.stdout) > 64 * 1024:
            return None
        rows = json.loads(done.stdout)
        if not isinstance(rows, list) or len(rows) > 128:
            return None
        if any(not isinstance(row, dict) or type(row.get("pid")) is not int
               or row["pid"] <= 0 or any(not isinstance(row.get(key), str) or not row[key]
                                        for key in ("uid", "command", "startTime")) for row in rows):
            return None
        return rows
    except (OSError, KeyError, ValueError, subprocess.SubprocessError):
        return None


def _codex_current_user():
    if sys.platform == "win32":
        rows = _windows_process_inspect("identity", str(os.getpid()))
        return rows[0]["uid"] if rows and len(rows) == 1 else None
    return os.getuid() if hasattr(os, "getuid") else None


def probe_codex_writer_lock(path: Path) -> tuple[str, str]:
    """Probe Codex's real advisory lock without changing the lock file."""
    try:
        before = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return "absent", "lock_absent"
    except OSError:
        return "unknown", "lock_stat_failed"
    if stat.S_ISLNK(before.st_mode):
        return "unknown", "lock_symlink"
    if not stat.S_ISREG(before.st_mode):
        return "unknown", "lock_not_regular"
    if fcntl is None and sys.platform != "win32":
        return "unknown", "lock_probe_unsupported"

    descriptor = None
    try:
        flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
            return "unknown", "lock_changed_while_opening"
        if sys.platform == "win32":
            return _windows_probe_lock(descriptor)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                return "held", "kernel_lock_held"
            return "unknown", "lock_probe_failed"
        try:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        except OSError:
            return "unknown", "lock_probe_release_failed"
        return "free", "kernel_lock_free"
    except OSError:
        return "unknown", "lock_open_failed"
    finally:
        if descriptor is not None:
            os.close(descriptor)


def parse_lsof_processes(output: str) -> list[dict]:
    """Parse lsof's NUL/newline-delimited PID, command, and UID fields."""
    processes: dict[int, dict] = {}
    current = None
    for token in re.split(r"[\0\n]", output):
        if len(token) < 2:
            continue
        field, value = token[0], token[1:].strip()
        if field == "p":
            try:
                pid = int(value)
            except ValueError:
                current = None
                continue
            if pid <= 0:
                current = None
                continue
            current = processes.setdefault(pid, {"pid": pid, "command": None, "uid": None})
        elif field == "c" and current is not None:
            current["command"] = value or None
        elif field == "u" and current is not None:
            try:
                current["uid"] = int(value)
            except ValueError:
                current["uid"] = None
    return [processes[pid] for pid in sorted(processes)]


def _lsof_executable() -> str | None:
    for candidate in ("/usr/sbin/lsof", "/usr/bin/lsof"):
        if Path(candidate).is_file():
            return candidate
    return shutil.which("lsof")


def _process_start_time(pid: int) -> str | None:
    try:
        env = os.environ.copy()
        # ps formats lstart according to LC_TIME.  Bridges may be launched by
        # an interactive TUI with a different locale from relay workers, so a
        # localized value is not a stable PID-reuse identity.
        env["LC_ALL"] = "C"
        done = subprocess.run(
            ["ps", "-p", str(pid), "-o", "lstart="], capture_output=True,
            encoding="utf-8", errors="replace", timeout=DETECT_TIMEOUT, env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    value = done.stdout.strip() if done.returncode == 0 else ""
    return value or None


def _codex_lock_openers(path: Path) -> tuple[list[dict], str | None]:
    if sys.platform == "win32":
        rows = _windows_process_inspect("openers", str(path))
        return (rows, None) if rows is not None else ([], "windows_owner_inspection_failed")
    executable = _lsof_executable()
    if executable is None:
        return [], "lsof_unavailable"
    try:
        done = subprocess.run(
            [executable, "-nP", "-F0pcu", "--", str(path)], capture_output=True,
            encoding="utf-8", errors="replace", timeout=DETECT_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError):
        return [], "lsof_failed"
    processes = parse_lsof_processes(done.stdout)
    if done.returncode not in (0, 1) or (done.returncode == 1 and processes):
        return processes, "lsof_failed"
    for process in processes:
        process["startTime"] = _process_start_time(process["pid"])
    return processes, None


def _codex_lock_sample(path: Path) -> dict:
    writer_lock, probe_reason = probe_codex_writer_lock(path)
    openers, opener_error = _codex_lock_openers(path) if writer_lock == "held" else ([], None)
    return {
        "snapshot": _codex_lock_snapshot(path),
        "writerLock": writer_lock,
        "probeReason": probe_reason,
        "openers": openers,
        "openerError": opener_error,
    }


def inspect_codex_writer(home: Path, thread_id: str) -> dict:
    """Classify one candidate home from bounded, UUID-specific lock evidence."""
    lock_path = home / "thread-writer-locks" / f"{thread_id}.lock"
    before = _codex_lock_sample(lock_path)
    if before["writerLock"] != "held":
        activity = "inactive" if before["writerLock"] in ("absent", "free") else "unknown"
        return {"activity": activity, "writerLock": before["writerLock"],
                "reason": before["probeReason"]}

    time.sleep(CODEX_HOME_STABILITY_SECONDS)
    after = _codex_lock_sample(lock_path)
    result = {"activity": "unknown", "writerLock": after["writerLock"]}
    if before["snapshot"] != after["snapshot"]:
        return {**result, "reason": "lock_file_changed"}
    if after["writerLock"] != "held":
        return {**result, "reason": "lock_state_changed"}
    if before["openerError"] or after["openerError"]:
        return {**result, "reason": before["openerError"] or after["openerError"]}
    if len(before["openers"]) != 1 or len(after["openers"]) != 1:
        return {**result, "reason": "lock_owner_not_unique"}

    first, second = before["openers"][0], after["openers"][0]
    identity = ("pid", "uid", "command", "startTime")
    if any(first.get(key) != second.get(key) for key in identity):
        return {**result, "reason": "lock_owner_changed"}
    if first.get("startTime") is None:
        return {**result, "reason": "lock_owner_start_time_unknown"}
    current_uid = _codex_current_user()
    if current_uid is None or first.get("uid") != current_uid:
        return {**result, "reason": "lock_owner_wrong_user"}
    command = str(first.get("command") or "").lower()
    if sys.platform == "win32" and command.endswith(".exe"):
        command = command[:-4]
    if command != "codex" and not command.startswith("codex-"):
        return {**result, "reason": "lock_owner_not_codex"}
    return {
        "activity": "live_writer", "writerLock": "held",
        "ownerPid": first["pid"], "ownerStable": True,
        "ownerStartTime": first["startTime"],
        "reason": "stable_live_writer",
    }


def _home_resolution(status: str, selected: Path | None, reason: str,
                     candidates: list[dict]) -> dict:
    return {
        "schemaVersion": 1,
        "status": status,
        "selected": str(selected) if selected is not None else None,
        "reason": reason,
        "candidates": candidates,
    }


def resolve_codex_home(args: argparse.Namespace, selected: Path,
                       thread_id: str) -> tuple[Path, dict]:
    """Select a destination home or fail closed with structured evidence."""
    explicit = bool(getattr(args, "codex_home", None))
    inactive_opt_in = bool(getattr(args, "allow_inactive_codex_home", False))
    wake = bool(getattr(args, "wake", False))
    if inactive_opt_in and not explicit:
        resolution = _home_resolution(
            "unknown", None, "inactive_opt_in_requires_explicit_home", []
        )
        raise CcPeerError(
            "--allow-inactive-codex-home requires --codex-home; nothing queued.",
            {"codexHomeResolution": resolution},
        )
    homes = known_codex_homes(selected)
    candidates = [
        {"codexHome": str(home), "savedThread": None,
         "writerLock": "not_checked", "reason": "not_inspected"}
        for home in homes
    ]
    for home, candidate in zip(homes, candidates):
        check_codex_storage(home)
        db = home / "state_5.sqlite"
        if not db.is_file():
            candidate["savedThread"] = False
            candidate["reason"] = "state_db_absent"
            if home == selected:
                continue
            resolution = _home_resolution(
                "unknown", None, "home_inventory_unreadable", candidates
            )
            raise CcPeerError(
                f"Cannot check Codex home {home}: state_5.sqlite is absent; "
                "nothing queued.", {"codexHomeResolution": resolution},
            )
        try:
            candidate["savedThread"] = _codex_thread_is_saved(home, thread_id)
        except sqlite3.Error as exc:
            candidate["reason"] = "state_db_unreadable"
            resolution = _home_resolution(
                "unknown", None, "home_inventory_unreadable", candidates
            )
            raise CcPeerError(
                f"Cannot check Codex home {home}: {exc}; select --codex-home "
                "explicitly before sending",
                {"codexHomeResolution": resolution},
            ) from exc
    matches = [candidate for candidate in candidates if candidate["savedThread"]]
    if not matches:
        # An unsaved first turn may already hold the native writer lock. This
        # is diagnostic evidence only: queueing still requires a saved thread.
        for home, candidate in zip(homes, candidates):
            candidate.update(inspect_codex_writer(home, thread_id))
        unsaved_live = [candidate for candidate in candidates
                        if candidate.get("activity") == "live_writer"]
        if len(unsaved_live) == 1 and (not explicit or unsaved_live[0]["codexHome"] == str(selected)):
            resolution = _home_resolution(
                "unknown", None, "thread_not_yet_persisted", candidates
            )
            raise NoTargetError(
                f"Codex thread {thread_id} has a live writer but is not saved yet. "
                "Wait for its first turn to finish; nothing queued.",
                {"codexHomeResolution": resolution},
            )
        resolution = _home_resolution(
            "unknown", None, "thread_not_saved_in_known_homes", candidates
        )
        raise NoTargetError(
            f"No saved Codex thread {thread_id} in known homes; nothing queued.",
            {"codexHomeResolution": resolution},
        )

    by_home = {str(home): home for home in homes}
    for candidate in matches:
        candidate.update(inspect_codex_writer(by_home[candidate["codexHome"]], thread_id))
    live = [candidate for candidate in matches if candidate.get("activity") == "live_writer"]
    unknown = any(candidate.get("activity") == "unknown" for candidate in matches)
    paths = ", ".join(candidate["codexHome"] for candidate in matches)
    if unknown:
        resolution = _home_resolution(
            "unknown", None, "active_writer_unverified", candidates
        )
        raise CcPeerError(
            f"Cannot verify every Codex writer for thread {thread_id} in homes: {paths}; "
            "nothing queued.", {"codexHomeResolution": resolution},
        )
    if len(live) > 1:
        resolution = _home_resolution(
            "ambiguous", None, "multiple_live_writers", candidates
        )
        raise CcPeerError(
            f"Multiple live Codex writers exist for thread {thread_id} in homes: {paths}; "
            "nothing queued.", {"codexHomeResolution": resolution},
        )
    if len(live) == 1:
        active = by_home[live[0]["codexHome"]]
        if explicit and active != selected:
            resolution = _home_resolution(
                "ambiguous", None, "explicit_home_conflicts_with_live_writer", candidates
            )
            raise CcPeerError(
                f"Explicit Codex home {selected} is not the unique live writer for thread "
                f"{thread_id}; the live writer is in {active}. Nothing queued and the home "
                "was not changed automatically.",
                {"codexHomeResolution": resolution},
            )
        status = "explicit" if explicit else "selected"
        reason = "explicit_live_writer" if explicit else "single_stable_live_writer"
        return active, _home_resolution(status, active, reason, candidates)

    if explicit and str(selected) not in {candidate["codexHome"] for candidate in matches}:
        resolution = _home_resolution(
            "unknown", None, "thread_not_saved_in_explicit_home", candidates
        )
        raise NoTargetError(
            f"No saved Codex thread {thread_id} in explicit home {selected}; nothing queued.",
            {"codexHomeResolution": resolution},
        )
    if explicit and (inactive_opt_in or wake):
        reason = "explicit_inactive_wake" if wake else "explicit_inactive_opt_in"
        return selected, _home_resolution("explicit", selected, reason, candidates)

    resolution = _home_resolution(
        "ambiguous", None, "inactive_queue_requires_opt_in", candidates
    )
    raise CcPeerError(
        f"All saved copies of Codex thread {thread_id} are inactive in homes: {paths}. "
        "To queue for a future resume, select one with --codex-home and add "
        "--allow-inactive-codex-home; nothing queued.",
        {"codexHomeResolution": resolution},
    )


def revalidate_codex_home(root: Path, thread_id: str, resolution: dict) -> None:
    reason = resolution.get("reason")
    live_selection = reason in ("single_stable_live_writer", "explicit_live_writer")
    inactive_selection = reason in ("explicit_inactive_opt_in", "explicit_inactive_wake")
    if not (live_selection or inactive_selection):
        return
    previous = next(
        candidate for candidate in resolution["candidates"]
        if candidate["codexHome"] == str(root)
    )
    updated = []
    for candidate in resolution["candidates"]:
        current = (
            inspect_codex_writer(Path(candidate["codexHome"]), thread_id)
            if candidate.get("savedThread")
            else candidate
        )
        updated.append({**candidate, **current})

    selected = next(
        candidate for candidate in updated if candidate["codexHome"] == str(root)
    )
    competitors = [
        candidate for candidate in updated
        if candidate.get("savedThread") and candidate["codexHome"] != str(root)
    ]
    if live_selection:
        if (
            (selected.get("activity"), selected.get("writerLock"),
             selected.get("ownerPid"), selected.get("ownerStartTime"))
            == ("live_writer", "held", previous.get("ownerPid"),
                previous.get("ownerStartTime"))
            and all(candidate.get("activity") == "inactive" for candidate in competitors)
        ):
            return
    elif (
        selected.get("activity") == "inactive"
        and all(candidate.get("activity") == "inactive" for candidate in competitors)
    ):
        return
    failed = _home_resolution(
        "unknown", None, "writer_evidence_changed_before_queue", updated
    )
    raise CcPeerError(
        f"Codex writer evidence for {thread_id} changed before queue submission; nothing queued. "
        "Retry discovery or select --codex-home explicitly.",
        {"codexHomeResolution": failed},
    )


def count_unsaved_codex_writers(home: Path, *, limit: int = 256) -> tuple[int, bool]:
    """Bounded, read-only check for live writer locks absent from the state DB."""
    directory = home / "thread-writer-locks"
    try:
        entries = sorted(path for path in directory.iterdir() if path.suffix == ".lock")
    except FileNotFoundError:
        return 0, False
    count = 0
    for path in entries[:limit]:
        thread_id = path.stem
        try:
            if str(uuid.UUID(thread_id)) != thread_id or _codex_thread_is_saved(home, thread_id):
                continue
        except ValueError:
            continue
        if inspect_codex_writer(home, thread_id).get("activity") == "live_writer":
            count += 1
    return count, len(entries) > limit


def codex_executable(args: argparse.Namespace) -> str:
    requested = getattr(args, "codex_bin", None) or "codex"
    executable = shutil.which(os.path.expanduser(requested))
    if executable is None:
        raise CcPeerError(f"Codex executable not found: {requested!r}; set --codex-bin on the destination")
    return str(Path(executable).absolute())


def discover_codex(args: argparse.Namespace) -> list[dict]:
    """Experimental saved-session discovery; never write Codex's internal DB."""
    root = codex_home(args)
    policy = getattr(args, "_codex_discovery_include_ordinary_preferences", None)
    include_ordinary_preferences = policy if type(policy) is bool else sys.platform == "darwin"
    _check_codex_discovery_storage(root, include_ordinary_preferences=include_ordinary_preferences)
    db = root / "state_5.sqlite"
    if not db.is_file():
        raise CcPeerError(f"Codex state_5.sqlite not found in {root}; check --codex-home (tested with CLI 0.154.0)")
    try:
        conn = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=3)
        try:
            conn.execute("PRAGMA query_only=ON")
            source_limit = getattr(args, "codex_source_limit", None)
            if source_limit is not None:
                if type(source_limit) is not int or not 1 <= source_limit <= CODEX_SOURCE_MAX_ROWS:
                    raise CcPeerError(f"--codex-source-limit must be between 1 and {CODEX_SOURCE_MAX_ROWS}")
                # Pin schema, validation and bounded rows to one home snapshot.
                conn.execute("BEGIN")
            columns = {row[1] for row in conn.execute("PRAGMA table_info(threads)")}
            required = {"id", "title", "cwd", "updated_at", "archived", "rollout_path"}
            if not required <= columns:
                raise CcPeerError("Unsupported Codex threads schema; missing: " + ", ".join(sorted(required - columns)))
            name = "COALESCE(NULLIF(name, ''), NULLIF(title, ''), id)" if "name" in columns else "COALESCE(NULLIF(title, ''), id)"
            where = "" if getattr(args, "all", False) else " WHERE archived = 0"
            if source_limit is not None:
                # Preserve dirty ID/timestamp detection even outside the window,
                # without fetching full rows. This can still scan all metadata.
                invalid = "(typeof(id) != 'text' OR id COLLATE BINARY = '' OR typeof(updated_at) NOT IN ('integer', 'real'))"
                if conn.execute("SELECT 1 FROM threads" + where +
                                (" AND " if where else " WHERE ") + invalid + " LIMIT 1").fetchone():
                    raise CcPeerError("Unsupported Codex row; expected a thread ID and numeric updated_at")
            query = f"SELECT id, {name}, cwd, updated_at, archived FROM threads" + where
            id_order = "id COLLATE BINARY"
            if source_limit is not None and conn.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
                # BINARY compares database-encoding bytes: UTF-16 byte order
                # need not match the existing Python code-point sort. Keep
                # readable UTF-16 homes while selecting the correct prefix.
                conn.create_collation("session_peer_id", lambda left, right: (left > right) - (left < right))
                id_order = "id COLLATE session_peer_id"
            query += (" ORDER BY updated_at DESC, id ASC" if source_limit is None else
                      " ORDER BY updated_at DESC, " + id_order + " ASC")
            parameters = ()
            if source_limit is not None:
                query += " LIMIT ?"
                parameters = (source_limit + 1,)
            return [{"agent": "codex", "id": r[0], "name": str(r[1]).splitlines()[0][:120], "cwd": r[2],
                     "updatedAt": r[3], "archived": bool(r[4]),
                     "codexHome": str(root), "stateDb": str(db)} for r in conn.execute(query, parameters)]
        finally:
            conn.close()
    except sqlite3.Error as exc:
        raise CcPeerError(f"Cannot read Codex state DB at {db}: {exc}") from exc


def codex_thread(target: str) -> str:
    value = target.removeprefix("codex:")
    if not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", value):
        raise CcPeerError("Codex target must be codex:<full-thread-uuid>")
    return str(uuid.UUID(value))


def check_codex_message(text: str) -> None:
    size = len(text.encode("utf-8"))
    if "\x00" in text:
        raise CcPeerError("Codex messages cannot contain NUL characters (CLI argument limitation)")
    if size > MAX_CODEX_MESSAGE_BYTES:
        raise CcPeerError(f"Codex message is {size} UTF-8 bytes; session-peer limit is {MAX_CODEX_MESSAGE_BYTES}, including headers")


def codex_queue_argv(executable: str, thread_id: str, text: str) -> list[str]:
    return [executable, "queue", "--thread", thread_id, "--message=" + text]


def windows_command_units(argv: list[str]) -> int:
    """CreateProcessW budget, including quoting and the terminating NUL."""
    return len(subprocess.list2cmdline(argv).encode("utf-16-le")) // 2 + 1


def _queue_codex(args: argparse.Namespace, text: str) -> dict:
    thread_id = codex_thread(args.to)
    check_codex_message(text)
    executable = codex_executable(args)
    argv = codex_queue_argv(executable, thread_id, text)
    if os.name == "nt" and windows_command_units(argv) > 32767:
        raise CcPeerError("Framed Codex command exceeds the Windows command-line limit",
                          {"status": "refused", "submitted": False,
                           "reason": "native_windows_command_too_long", "retryAllowed": False,
                           "consumptionConfirmed": False})
    selected = codex_home(args)
    root, home_resolution = resolve_codex_home(args, selected, thread_id)
    if getattr(args, "_address_expected_writer", None) is not None:
        require_address_writer(args, root, thread_id, home_resolution)
    native_home = getattr(args, "codex_native_home", None)
    # Dry-run applies the same storage boundary as the real submission.
    queue_cwd = codex_queue_storage_preflight(args, root, thread_id)
    include_ordinary_preferences = (True if getattr(args, "wake", False) else
        codex_queue_preference_policy(executable, root, queue_cwd, native_home))
    check_codex_storage(root, cwd=queue_cwd, include_ordinary_preferences=include_ordinary_preferences)
    check_codex_consumer_storage(root, thread_id, native_home=native_home,
                                 include_ordinary_preferences=include_ordinary_preferences)
    result = {"ok": True, "target": {"agent": "codex", "id": thread_id},
              "chars": len(text), "dryRun": args.dry_run,
              "codexHome": str(root), "submitted": not args.dry_run,
              "consumptionConfirmed": False,
              "status": "validated" if args.dry_run else "queued",
              "codexHomeResolution": home_resolution}
    if args.dry_run:
        discovery_args = argparse.Namespace(codex_home=str(root), all=True,
            _codex_discovery_include_ordinary_preferences=include_ordinary_preferences)
        if not any(s["id"] == thread_id for s in discover_codex(discovery_args)):
            raise NoTargetError(f"No saved Codex thread {thread_id} in {root}")
        return result
    try:
        revalidate_codex_home(root, thread_id, home_resolution)
    except CcPeerError:
        if getattr(args, "_address_expected_writer", None) is not None:
            raise address_refused("address_writer_changed") from None
        raise
    # Relay receivers on WSL inspect the native Windows state DB through its
    # mounted POSIX path, but the native codex.exe process needs the Windows
    # spelling of that same home.  This private adapter value is derived from
    # operator policy; it is never accepted from a paired request.
    process_home = native_home or str(root)
    env = codex_process_environment(root, process_home, cwd=queue_cwd, include_ordinary_preferences=include_ordinary_preferences)
    check_codex_consumer_storage(root, thread_id, native_home=native_home,
                                 include_ordinary_preferences=include_ordinary_preferences)
    try:
        if getattr(args, "_address_expected_writer", None) is not None:
            # Compare to the selected observation again at the effect boundary;
            # this is not an atomic native incarnation precondition.
            try:
                revalidate_codex_home(root, thread_id, home_resolution)
            except CcPeerError:
                raise address_refused("address_writer_changed") from None
            require_address_writer(args, root, thread_id, home_resolution)
        # Keep leading dashes inside the option value, including with --no-from.
        done = subprocess.run(argv, cwd=None if native_home else str(queue_cwd),
                              env=env, capture_output=True, encoding="utf-8", errors="replace",
                              timeout=CODEX_QUEUE_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise CcPeerError(
            "Codex queue timed out; submission outcome unknown. Do not automatically retry; "
            "check the target queue before retrying.",
            {"status": "unknown", "reason": "outcome_unknown", "retryAllowed": False},
        ) from exc
    except OSError as exc:
        raise CcPeerError(f"Could not execute Codex queue: {exc}") from exc
    if done.returncode:
        detail = (done.stderr.strip() or done.stdout.strip())[:2000]
        raise CcPeerError(f"Codex queue failed (exit {done.returncode}, home {root}): {detail}")
    match = re.search(r"^Queued message (\S+) for thread " + re.escape(thread_id) + r"\.$", done.stdout, re.MULTILINE)
    if match:
        result["queueId"] = match.group(1)
    return result


# Wake uses the native app-server lifecycle: unlike exec resume, thread/resume
# does not insert a second user prompt. Supported versions are evidence-based.
CODEX_WAKE_VERSIONS = {"codex-cli 0.154.0"}


def wake_refused(reason: str, message: str) -> CcPeerError:
    return CcPeerError(message, {"submitted": False, "consumptionConfirmed": False,
                               "wake": {"status": "refused", "reason": reason}})


def codex_wake_preflight(root: Path, thread_id: str, executable: str) -> dict:
    check_codex_storage(root)
    if fcntl is None or sys.platform not in ("darwin", "linux"):
        raise wake_refused("unsupported_platform", "Codex wake supports macOS/Linux only")
    try:
        version = subprocess.run([executable, "--version"], capture_output=True, text=True,
                                 timeout=5, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise wake_refused("version_unavailable", "Cannot establish native Codex wake support") from exc
    if version not in CODEX_WAKE_VERSIONS:
        raise wake_refused("unsupported_version", f"Codex wake is not validated for {version}")
    # Validated 0.154.0 wake always includes ordinary CF preferences. Ordinary
    # queue paths select their own version policy; this does not expand wake.
    check_codex_storage(root, include_ordinary_preferences=True)
    try:
        with contextlib.closing(sqlite3.connect((root / "state_5.sqlite").as_uri() + "?mode=ro", uri=True, timeout=3)) as conn:
            conn.execute("PRAGMA query_only=ON")
            row = conn.execute("SELECT cwd, archived, rollout_path FROM threads WHERE id=?", (thread_id,)).fetchone()
    except sqlite3.Error as exc:
        raise wake_refused("state_unavailable", "Cannot read Codex wake target") from exc
    if row is None:
        raise wake_refused("missing_thread", "Codex wake target does not exist")
    cwd, archived, rollout = row
    if archived:
        raise wake_refused("archived_thread", "Archived Codex threads cannot be woken")
    if not isinstance(cwd, str) or not Path(cwd).is_absolute() or not Path(cwd).is_dir():
        raise wake_refused("cwd_unavailable", "Original Codex working directory is unavailable")
    cwd = str(codex_physical_cwd(Path(cwd)))
    # The wake app-server starts in the thread's directory and loads its layers.
    check_codex_storage(root, cwd=Path(cwd), include_ordinary_preferences=True)
    if not isinstance(rollout, str) or not Path(rollout).is_file() or Path(rollout).stat().st_size == 0:
        raise wake_refused("uninitialized_thread", "Codex wake requires an initialized rollout")
    writer = inspect_codex_writer(root, thread_id)
    if writer["activity"] == "unknown":
        raise wake_refused("writer_unknown", "Cannot safely establish Codex writer ownership")
    return {"cwd": cwd, "writer": writer, "version": version}


@contextlib.contextmanager
def codex_wake_guard(root: Path, thread_id: str):
    directory = root / "session-peer" / "wake-locks"
    try:
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        for path, unsafe_bits in ((directory.parent, 0o022), (directory, 0o077)):
            info = path.lstat()
            if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
                    or info.st_mode & unsafe_bits):
                raise ValueError("unsafe wake directory")
        fd = os.open(directory / (thread_id + ".lock"),
                     os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            if not wake_state_file_private(os.fstat(fd)):
                raise ValueError("unsafe wake state file")
        except (OSError, ValueError):
            os.close(fd)
            raise
    except (OSError, ValueError) as exc:
        raise wake_refused("wake_rate_state_invalid", "Wake state ownership or permissions are unsafe; nothing queued") from exc
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise wake_refused("wake_in_progress", "Another session-peer wake is in progress; nothing submitted") from exc
        yield fd
    finally:
        os.close(fd)


CODEX_WAKE_CLEANUP_GRACE = 0.2
CODEX_WAKE_CLEANUP_WAIT = 3
CODEX_WAKE_CLEANUP_PS_TIMEOUT = 1
# A containing CLI must remain alive through TERM, both Darwin zombie probes,
# escalation and wait(). Its app-server runs in a separate owned session.
CODEX_WAKE_CLEANUP_BUDGET = (CODEX_WAKE_CLEANUP_GRACE + CODEX_WAKE_CLEANUP_WAIT
                           + 2 * CODEX_WAKE_CLEANUP_PS_TIMEOUT)


def stop_codex_wake(process, grace: float = CODEX_WAKE_CLEANUP_GRACE) -> None:
    # This Popen was started in a new session and has not been polled/reaped.
    # Keep its PID reserved through escalation, even when the leader exits
    # promptly on TERM. Never reuse a saved group ID after wait() has run.
    if process.returncode is not None:
        return
    def signal_group(number):
        try:
            os.killpg(process.pid, number)
        except ProcessLookupError:
            pass
        except PermissionError:
            # Darwin reports EPERM for a group containing only zombies.
            # Do not hide a denial while any member is still running.
            if sys.platform != 'darwin':
                raise
            members = subprocess.run(['ps', '-o', 'stat=', '-g', str(process.pid)],
                                     capture_output=True, text=True, timeout=CODEX_WAKE_CLEANUP_PS_TIMEOUT)
            if members.returncode not in (0, 1) or any(
                    not line.strip().startswith('Z') for line in members.stdout.splitlines() if line.strip()):
                raise
    try:
        try:
            signal_group(signal.SIGTERM)
            time.sleep(grace)
        except ProcessLookupError:
            pass
    finally:
        try:
            signal_group(signal.SIGKILL)
        finally:
            process.wait(timeout=CODEX_WAKE_CLEANUP_WAIT)


def run_codex_wake(executable: str, root: Path, thread_id: str, cwd: str, timeout: float,
                   *, wake_context: dict | None = None) -> dict:
    """Resume one thread, await one turn, and own/clean up the native process."""
    cwd = str(codex_physical_cwd(Path(cwd)))
    process = None
    def cancelled(signum, frame):
        raise KeyboardInterrupt
    managed_signals = (signal.SIGTERM, signal.SIGHUP)
    previous_signals = {number: signal.signal(number, cancelled) for number in managed_signals}
    outcome = {"status": "unknown", "reason": "activation_outcome_unknown"}
    deadline = time.monotonic() + timeout
    try:
        # Do not stream transcript-bearing native stdout or arbitrary stderr
        # into CLI JSON. Only lifecycle states and bounded error text escape.
        with tempfile.TemporaryFile() as diagnostics:
            process = subprocess.Popen([executable, "app-server"], cwd=cwd,
                env={**codex_process_environment(root, cwd=Path(cwd), include_ordinary_preferences=True),
                     **(wake_chain_environment(wake_context) if wake_context else {})}, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=diagnostics, start_new_session=True)
            selector = selectors.DefaultSelector()
            selector.register(process.stdout, selectors.EVENT_READ)
            pending = b""
            resumed = False
            completed = False

            def send(value: dict) -> None:
                process.stdin.write((json.dumps(value) + "\n").encode())
                process.stdin.flush()

            send({"id": 1, "method": "initialize", "params": {
                "clientInfo": {"name": "session-peer-wake", "version": __version__}}})
            try:
                while time.monotonic() < deadline:
                    ready = selector.select(max(0, deadline - time.monotonic()))
                    if not ready:
                        break
                    data = os.read(process.stdout.fileno(), 65536)
                    if not data:
                        return {"status": "failed", "reason": "native_process_exited"}
                    pending += data
                    if len(pending) > 16 * 1024 * 1024:
                        return {"status": "failed", "reason": "native_response_too_large"}
                    while b"\n" in pending:
                        line, pending = pending.split(b"\n", 1)
                        value = json.loads(line)
                        if "method" in value and "id" in value:
                            # Never auto-approve commands, permissions or tools.
                            send({"id": value["id"], "error": {
                                "code": -32601, "message": "Interactive approval unavailable in session-peer wake"}})
                            return {"status": "failed", "reason": "approval_required"}
                        if value.get("id") in (1, 2) and "error" in value:
                            return {"status": "failed", "reason": "native_resume_rejected",
                                    "error": str(value["error"].get("message", "Native error"))[:1000]}
                        if value.get("id") == 1:
                            send({"method": "initialized"})
                            send({"id": 2, "method": "thread/resume", "params": {
                                "threadId": thread_id, "cwd": cwd, "excludeTurns": True}})
                        elif value.get("id") == 2:
                            actual = value.get("result", {}).get("thread", {}).get("id")
                            if actual != thread_id:
                                return {"status": "failed", "reason": "native_thread_mismatch"}
                            resumed = True
                        elif value.get("method") == "turn/completed":
                            params = value.get("params", {})
                            if params.get("threadId") == thread_id:
                                turn = params.get("turn", {})
                                if turn.get("status") != "completed":
                                    return {"status": "failed", "reason": "native_turn_failed",
                                            "error": str((turn.get("error") or {}).get("message", "Native turn failed"))[:1000]}
                                completed = True
                        if resumed and completed:
                            return {"status": "completed", "reason": "native_turn_completed"}
                outcome = {"status": "timed_out", "reason": "activation_deadline_exceeded"}
            finally:
                selector.close()
    except (OSError, ValueError) as exc:
        outcome = {"status": "failed", "reason": "native_transport_failed",
                   "error": type(exc).__name__}
    finally:
        try:
            if process is not None:
                try:
                    stop_codex_wake(process)
                finally:
                    for stream in (process.stdin, process.stdout):
                        if stream is not None:
                            stream.close()
        finally:
            for number, handler in previous_signals.items():
                signal.signal(number, handler)
    return outcome


def queue_codex(args: argparse.Namespace, text: str) -> dict:
    if not getattr(args, "wake", False):
        return _queue_codex(args, text)
    provenance = wake_chain_context(args)
    text = wake_chain_message(provenance, text)
    thread_id = codex_thread(args.to)
    check_codex_message(text)
    try:
        root, resolution = resolve_codex_home(args, codex_home(args), thread_id)
    except CcPeerError as exc:
        resolution = exc.details.get("codexHomeResolution")
        if resolution and resolution.get("reason") == "active_writer_unverified":
            exc.details.setdefault(
                "wake", {"status": "refused", "reason": "writer_unknown"}
            )
        raise
    executable = codex_executable(args)
    preflight = codex_wake_preflight(root, thread_id, executable)
    selected = argparse.Namespace(**vars(args))
    selected.codex_home = str(root)
    if args.dry_run:
        result = _queue_codex(selected, text)
        result["wakeProvenance"] = dict(provenance)
        result["wake"] = {"status": "validated", "reason": "dry_run", "cwd": preflight["cwd"]}
        return result
    with codex_wake_guard(root, thread_id) as guard_fd:
        revalidate_codex_home(root, thread_id, resolution)
        preflight = codex_wake_preflight(root, thread_id, executable)
        # A known active writer only receives the existing queue submission;
        # it does not start another native process or consume an activation.
        initially_active = preflight.get("writer", {}).get("activity") == "live_writer"
        # Storage refusals must not consume a wake reservation.
        codex_queue_storage_preflight(selected, root, thread_id)
        if not initially_active:
            wake_target_rate_reserve(guard_fd)
        result = _queue_codex(selected, text)
        result["wakeProvenance"] = dict(provenance)
        result["codexHomeResolution"] = resolution
        try:
            writer = inspect_codex_writer(root, thread_id)
            if writer["activity"] == "live_writer":
                wake = {"status": "already_active", "reason": "stable_live_writer"}
            elif writer["activity"] == "unknown" or initially_active:
                wake = {"status": "refused", "reason": "writer_changed_after_submission"}
            else:
                wake = run_codex_wake(executable, root, thread_id, preflight["cwd"],
                                      getattr(args, "wake_timeout", 30), wake_context=provenance)
        except KeyboardInterrupt:
            wake = {"status": "unknown", "reason": "activation_interrupted"}
        except Exception as exc:
            wake = {"status": "unknown", "reason": "activation_outcome_unknown", "error": type(exc).__name__}
        result["wake"] = {**wake, "cwd": preflight["cwd"]}
        result["ok"] = wake["status"] in ("completed", "already_active")
        return result


def codex_remote_options(args: argparse.Namespace) -> list[str]:
    argv = []
    for attribute, flag in (("codex_home", "--codex-home"), ("codex_bin", "--codex-bin")):
        value = getattr(args, attribute, None)
        if value:
            argv.extend([flag, value])
    if getattr(args, "wake", False):
        argv += ["--wake", "--wake-timeout", str(args.wake_timeout)]
        argv += wake_chain_options(wake_chain_context(args))
    if getattr(args, "allow_inactive_codex_home", False):
        argv.append("--allow-inactive-codex-home")
    return argv


def render_codex(sessions: list[dict], where: str) -> str:
    sessions, where = human_text(sessions), human_text(where)
    rows = [f"Saved Codex sessions on {where} (execution state unknown):", "THREAD  NAME  ARCHIVED  CWD  CODEX HOME"]
    rows.extend(f"{s['id']}  {s['name']}  {s['archived']}  {s['cwd']}  {s.get('codexHome', '-')}" for s in sessions)
    return "\n".join(rows) if sessions else f"No saved Codex sessions on {where}."


def codex_submission_text(result: dict, where: str) -> str:
    result, where = human_text(result), human_text(where)
    home = f" (Codex home: {result['codexHome']})" if "codexHome" in result else ""
    if result.get("submitted") is False and result.get("ok") is False and "wake" in result:
        reason = result.get("error") or result["wake"].get("reason", "refused")
        return f"Codex wake refused on {where}{home}: {reason}; nothing queued."
    if result["dryRun"]:
        return f"Validated Codex thread {result['target']['id']} on {where}{home}; nothing queued (submission not guaranteed)."
    if "wake" in result:
        wake = result["wake"]
        return (f"Queued for Codex thread {result['target']['id']} on {where}{home}; "
                f"wake={wake['status']} ({wake['reason']}); consumption not confirmed. "
                f"{wake.get('error', '')} "
                f"Queue ID: {result.get('queueId', 'unknown')}. Do not resend automatically.")
    return f"Queued for Codex thread {result['target']['id']} on {where}{home}; consumption not confirmed."
