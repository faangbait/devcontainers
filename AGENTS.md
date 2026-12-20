# Instructions

This repository builds sandboxes.

Agents working on this repository are running inside a sandbox built by this devcontainer. See @oci-env skill.

Any changes requested are not being requested against THIS environment, but against the declarative provisioning in `src/.devcontainer/`, so that they propogate into EVERY environment.

After making changes, bump the relevent SemVer in `examples/src`. Making changes to common settings (affecting every tag), sync all the examples to an identical patch version (even if that means some examples skip over versions).

@README.md
