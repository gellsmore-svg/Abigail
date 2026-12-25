# Install Abigail

Abigail comes in one package, the Digital Mind, together with Noah and everything they need. The package has its own Python. It
asks for no administrator, no Git and no access to any repository, starts no service, and uses no network while it installs.

You need 64-bit Linux, WSL or Windows 10 or later, and one AI host already signed in: Claude Code, Codex or Kiro.

## Get the package

It holds private components, so it is released only in the private repository [Noah](https://github.com/gellsmore-svg/Noah/releases). Whoever can read
that repository can download it, in the browser or with GitHub's own tool, and may pass the file to the person who installs it:

```bash
gh release download digital-mind-0.4.0 -R gellsmore-svg/Noah -p '*linux-x64.tar.gz' -p SHA256SUMS      # Linux and WSL
gh release download digital-mind-0.4.0 -R gellsmore-svg/Noah -p '*windows-x64.zip' -p SHA256SUMS       # Windows
sha256sum -c --ignore-missing SHA256SUMS                                                               # Linux and WSL
```

In PowerShell, compare `Get-FileHash digital-mind-0.4.0-windows-x64.zip` with the line in `SHA256SUMS`.

## Install and begin

**Linux and WSL**

```bash
tar xzf digital-mind-0.4.0-linux-x64.tar.gz && ./digital-mind-0.4.0/install.sh
```

**Windows:** unpack the zip file and run `install.cmd` in its folder.

Then, in a new terminal:

```bash
digital-mind status
abigail new personal --domain "What this mind may remember, in a sentence" --participant "Your name"
abigail claude        # or: abigail codex, in any project folder
noah                  # the same mind in your browser
```

The domain is your permission: Abigail remembers what is pertinent to it, without asking each time. [Getting started](https://github.com/gellsmore-svg/Noa/blob/main/distribution/package/GETTING-STARTED.md)
takes you through the first quarter of an hour. It is also in the package.

## Upgrade, go back, remove

| | |
| --- | --- |
| `digital-mind upgrade FILE` | Goes to the version in a downloaded package. Close open sessions first |
| `digital-mind rollback` | Goes back to the version before |
| `digital-mind status` | Checks every file, and reads every mind through |
| `digital-mind remove` | Removes the software. Your minds stay in `~/.abigail` |

The software is in `~/.local/share/digital-mind`, or `%LOCALAPPDATA%\DigitalMind` on Windows, and the minds are apart from it in `~/.abigail`. No secrets are kept in
either: signing in belongs to your AI host. An upgrade first saves each mind, and tries the new version on a copy. If anything fails, the version in use stays.

**If you already have Abigail from an earlier installation,** install the package. It finds your mind, saves it and carries it over. Then take
`~/.abigail/venv` off your PATH, so that `abigail` means the new one. Check with `abigail --version`, which should say 0.4.0.

## Which systems and hosts

[Platforms and hosts](docs/platforms-and-hosts.md) says what has been run on each, and what has not.

## Biblical enquiry through Ed (optional)

[Ed](https://github.com/gellsmore-svg/Ed) is a separate program with its own corpus. If you have both:

```bash
abigail setup --ed /path/to/ed-witness --ed-corpus /path/to/ed-corpus.sqlite
```

Ed records each search that Abigail makes in that corpus. Point to a copy if you want yours left as it is.

## From source, to work on Abigail

This needs Python 3.11 or later, Git, and access to the private repository Jethro if you want tasks (`gh auth login && gh auth setup-git`).

```bash
python3 -m venv ~/abigail-dev && ~/abigail-dev/bin/pip install "git+https://github.com/gellsmore-svg/Abigail"
~/abigail-dev/bin/abigail new try --domain "Trying Abigail" --trial
```

`new` and `setup` fetch the exact version of each supplier that Abigail is tested with. The package is built by [Noa](https://github.com/gellsmore-svg/Noa/tree/main/distribution).

## For an assistant doing this

- Install and check locally. Do not push code, change the person's other settings, or install other services.
- On a machine that an employer manages, do nothing that its rules refuse, and look for no way round them.
- Ask what the domain should be. Do not choose a work domain for them: what is remembered can be sent to the model provider
  of whichever host they use.
- Report the version, the mind's name, what `digital-mind status` printed, and anything that did not work.
- Do not call a host supported because its configuration loads. Show one thing remembered in one session and used in another.
