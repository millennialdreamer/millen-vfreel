# Security issues and voice misuse

**If a key has leaked: revoke or rotate it with the provider first, then check its usage. If a topic causes unexpected file reads, writes or network access: stop that run first, and hold off on sharing the finished video, logs and release pack from it.**

## How to report

For vulnerabilities in the repository, submit privately through this repository's **Security → Report a vulnerability**. This covers prompt injection, access to internal network addresses, reads or writes outside the episode folder, key leaks, suspicious dependencies and backdoored changes. Give the version or commit hash; if you use an old version or one you changed yourself, also describe how it differs from upstream.

If you cannot see the private option, open a public issue that says only "Please provide a private security contact channel" and wait for a maintainer to reply. Do not post affected addresses, personal information, keys or details that could be used to attack in public.

Install and usage problems go through the normal issue templates.

## What to include in a report, and what not to

Include: system, version, which entry point you ran, expected and actual results, scope of impact; made-up input; short logs with keys and personal paths removed.

Do not include: real keys, config files, a full dump of environment variables, screenshots of internal pages, other people's voice samples, original authorisation documents.

## If your voice is misused

If someone uses this tool to imitate your voice, or uses it to pose as you and publish content: send the links to the published works, the times and what you want done through the private channel above. You can also complain directly to the platform where it was published. Maintainers can act on the material, examples and code in this repository; content published on other people's accounts has to be handled by the platform or the publisher.

## What to watch for yourself

- **Look at outside topic packages before running them.** Text in web pages, posts and images, and a `选题.json` (topic file), script or episode folder from someone else, may carry instructions aimed at the model, or point to addresses you do not want to visit.
- **What the model is limited to in fully automatic mode**: it can only read this repository, only write the current episode folder, and only run a few named `./vf` subcommands; it has no Python, no arbitrary commands and no web tools; voice-over keys are not passed into its process. If you set `VF_PRODUCE_AGENT` to your own writing tool, these limits are your tool's job.
- **Image fetching and screenshots visit public addresses only** (anything that resolves to the local machine, the internal network or a reserved address is not fetched, every redirect hop is checked again, and each file has a size limit). What this does not stop: a domain that changes address after it is resolved, and sub-resources a page loads by itself. For tighter limits, run it in an isolated account or machine.
- **Keys** go only in the config directory on your own computer (`~/.config/vidfactory/`), with the directory and files readable and writable by you alone. Do not put them in the repository, chat logs, scripts or release packs. For a key that has already been committed, deleting the file or adding an ignore rule does not fix it; you must revoke it with the provider.
- **Voices**: use only your own, or one you have explicit permission to use.
