
# UBI 10 / TypeScript (ubi10-typescript)

The prebuilt faangbait typescript image with three Dev Container Features, port forwarding and editor settings.

## Options

| Options Id | Description | Type | Default Value |
|-----|-----|-----|-----|


These examples share one set of options. Every image tag (`base`, `agents`,
`python`, `django`, `devops`, `typescript`, `rust`, `golang`) honours all of
them, so nothing below is specific to the template you copied. Each example
just demonstrates a different subset:

| Option | Shown in |
|---|---|
| `TZ` (a different zone in each) | all |
| `AWS_PROFILE` + `~/.aws/config` bootstrap | `ubi10-django` |
| Agent features with plugins and a version pin | `ubi10-django` (`claude`, `codex`) |
| Agent features with all defaults | `ubi10-python` (`opencode`) |
| Agent feature from a marketplace, newest release | `ubi10-rust` (`grok`) |
| Feature options: `pluginScope`, npm plugins, `secure-containers` | `ubi10-typescript` |
| `hostRequirements` | `ubi10-rust` |
| `remoteEnv`, `forwardPorts`, `portsAttributes` | `ubi10-typescript`, `forwardPorts` also in `ubi10-python` |
| Editor extensions and settings | `ubi10-rust`, `ubi10-typescript` |
| `postCreateCommand` as a string / as an object | `ubi10-python`, `ubi10-rust` / `ubi10-django`, `ubi10-typescript` |

## Time zone

Set `TZ` in `containerEnv` to an [IANA zone name](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones).
The image defaults to `America/Chicago`. It is applied when the container is
created, by linking `/etc/localtime` and writing `/etc/timezone` (see
`devcontainer-post-create`), so changing it needs a rebuild or recreate. An
unknown zone name is ignored silently.

## AWS SSO (aws-cli)

Setting `AWS_PROFILE` in `containerEnv` opts in to the image's AWS behaviour:
`ssh` is proxied through SSM, which is otherwise removed when the container is
created. Set `DISABLE_SSM_PROXY` to `true` to keep the profile but skip the
proxy.

The profile has to exist in `~/.aws/config`. The `configure-aws-sso`
`postCreateCommand` in `ubi10-django` writes one from a base64 blob, so account
IDs and SSO URLs stay out of plain sight in the file. Everything in it is a
placeholder. To make your own:

```bash
base64 -w0 < ~/.aws/config
```

Then run `aws sso login` inside the container to authenticate.

## Agents

The agent CLIs are Dev Container Features from
[faangbait/dnf-features](https://github.com/faangbait/dnf-features), for
example `claude`, `codex`, `grok` and `opencode`. See that repository for the
full list. Use one, several, or all of them.

- Leave `agentVersion` empty to take the newest release at build time, or set
  it to pin one.
- `pluginMarketplaces` and `plugins` install plugins on container creation.
  Every plugin must come from a marketplace listed in `pluginMarketplaces`.
  Failures are logged and skipped rather than failing the build.
- `claude` takes `pluginScope`: `local` (default) keeps enablement in this
  workspace's `.claude/settings.local.json`, `project` writes the shared
  `.claude/settings.json`, and `user` writes into the shared config directory.
  Installed Claude plugins are per container.
- Agent credentials and history live on the `portable-agents` volume at
  `/var/llms`, which every image except `base` mounts, so they survive
  rebuilds.

## Other features

`secure-containers` runs a rootless Docker daemon inside the container, with no
host socket and no privileged mode. Its options choose the Docker version and
which Compose and Buildx tooling is installed.

## Environment and ports

`containerEnv` is set on the container itself and is visible to every process,
including lifecycle commands. `remoteEnv` is set only for the tools that attach
to it (terminals, the editor). `forwardPorts` publishes ports to the host, and
`portsAttributes` labels them and chooses what happens when one starts
listening.

## Host requirements

`hostRequirements` declares the minimum CPUs, memory and storage for the
project. Hosts that honour the field (such as Codespaces) warn or choose a
larger machine.

## Editor

`customizations.vscode` adds extensions and settings. They are merged with the
ones already baked into the image, not replaced.

## Lifecycle commands

`postCreateCommand` runs once per container creation, after the image's and
features' own post-create commands. As a string it runs in a shell. As an
object, its entries run in parallel with each other, and all must succeed. By
default it runs in the background after the editor attaches.


---

_Note: This file was auto-generated from the [devcontainer-template.json](https://github.com/faangbait/devcontainers/blob/main/examples/src/ubi10-typescript/devcontainer-template.json).  Add additional notes to a `NOTES.md`._
