# What "built on the Blueprint" means

Getting a first version of a Home Assistant integration is cheap today. An agent can produce one in an afternoon, and it
often works. The effort is not there.

It starts afterwards: the second device model, the Home Assistant release that deprecates an API, the bug report from a
setup the maintainer does not have, the change that must not break installs that already exist. Whether an integration
survives that depends on things nobody sees in a demo.

An integration built on this blueprint starts with those things in place:

- checks that run before a change lands: lint, types, tests, an architecture check and hassfest
- a release process that derives versions and the changelog from the commit history
- a place and a procedure for recording architecture decisions, so a later change can find out why something is the way
  it is
- agent skills that carry current Home Assistant practice into the work

## What the seal does not say

It is not an official Home Assistant or Open Home Foundation mark, and it is not a quality guarantee. It says how the
project is built, not how well it is maintained today. The repository's releases and issues show that.

## If this integration is useful to you

Say so. Report problems with the details a maintainer needs to reproduce them. And if you can, support the maintainer:
the part of the work that does not show is still work.

## Building one yourself

The template is at [jpawlowski/ha-integration-blueprint](https://github.com/jpawlowski/ha-integration-blueprint).
