# session-peer control (private RC candidate)

Independent optional Node project. It does not change the dependency-free Python
CLI. It is not installed, exposed, or enabled by installing session-peer.

Requires Node 22.x from 22.24.0, Node 24.x from 24.24.0, or Node 26.x from 26.15.1, plus npm
and a C/C++ build toolchain if the better-sqlite3 prebuilt binary is unavailable.
OpenSSL is required for test-only certificate fixtures. Use `npm ci` to install
the versions pinned in `package-lock.json`.

```
npm ci
npm run typecheck
npm test
npm run build
```

Read [relay-auth](../docs/relay-auth.md) for policy, API, secrets, migration,
isolation, and the unverified integration gates. Never point this project's
SQLite adapter at the ontology vault or store credentials in this repository.
