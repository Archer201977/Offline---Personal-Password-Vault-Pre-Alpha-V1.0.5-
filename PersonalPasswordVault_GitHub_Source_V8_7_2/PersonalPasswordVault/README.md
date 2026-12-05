# Personal Password Vault

**Application version:** 1.0.5  
**Development build:** V8.7.2  
**Release stage:** Pre-Alpha

**A simple, offline password manager for Windows.**

Personal Password Vault is a desktop application designed to help users store and manage account credentials locally, without requiring a cloud account or cloud synchronization.

The project was initiated and directed by **Archie C. Valderrosa**. OpenAI's ChatGPT assisted with code generation, debugging, and implementation. Project direction, feature planning, testing, and feedback were provided by Archie.

> [!WARNING]
> **Pre-Alpha software.** This application is experimental and has not undergone an independent security audit or formal penetration test. Do not use it as your only password storage solution. Test with non-critical credentials and keep separate backups.

## Features

The V8.7.2 source includes:

- Local encrypted vault storage using AES-256-GCM.
- Master-password-based key derivation using Argon2id.
- Required setup of three recovery questions when creating a vault; existing vaults without recovery are prompted to configure it after a successful master-password unlock.
- Master-password reset using the configured recovery answers.
- Add, edit, delete, and categorize account entries.
- Built-in and custom category management.
- Search across account titles, URLs, usernames, categories, and notes (password values are excluded from search).
- Password generator.
- Password reveal and clipboard copy with automatic clipboard clearing.
- Encrypted vault backup and restore.
- Excel export.
- Dark and light themes and accent customization.
- System tray behavior and single-instance protection.

Feature behavior should be verified on the target Windows environment. This list describes functionality present in the source; it is not a claim of independent security validation.

## Requirements

- Windows (the application is designed for Windows).
- Python 3.13 or a compatible Python version.
- pip.

## Run from source

Clone or download this repository, open PowerShell in the project folder, then run:

```powershell
py -m pip install -r requirements.txt
py main.py
```

## Build the Windows executable

Install PyInstaller:

```powershell
py -m pip install pyinstaller
```

Build the application:

```powershell
py -m PyInstaller --noconfirm --clean --windowed --onedir --name PersonalPasswordVault --add-data "vault_icon.png;." --icon vault_icon.ico main.py
```

The build output will be created in:

```text
dist/PersonalPasswordVault/
```

Distribute the entire `PersonalPasswordVault` folder (for example, as a ZIP). Do not distribute only the `.exe`, because the folder contains required runtime files.

## Local vault storage

The encrypted vault is stored in the current Windows user's profile:

```text
%USERPROFILE%\.personal_password_vault\vault.pvlt
```

The source repository and application package do not need to contain a user's vault. **Never commit or share your `vault.pvlt` file, encrypted backups, or exported credential spreadsheets.**

The application is designed for local storage and does not provide cloud synchronization.

## Important security and recovery notes

- Keep the master password safe.
- Choose recovery answers that are difficult for other people to guess, and remember the exact answers you entered.
- Recovery answers are used to protect access to the vault's encryption key. If the master password is forgotten and the recovery answers cannot be provided, the vault may be permanently inaccessible.
- Make regular encrypted backups and store them separately from the computer.
- Excel exports contain readable, unencrypted credentials. Protect them carefully and delete them securely when no longer needed.
- Anyone with access to an unlocked Windows session may be able to interact with the application. Use a secured Windows account and lock your computer when unattended.
- The use of established cryptographic libraries does not by itself establish that the overall application is secure. The implementation has not been independently audited.

## Reporting bugs

Please open a GitHub Issue and include:

- Application version (1.0.5 / V8.7.2).
- Windows version.
- Steps to reproduce the issue.
- Relevant error messages or screenshots, after checking that they contain no private information.

**Never attach or paste** your master password, saved credentials, recovery answers, `vault.pvlt`, encrypted backups, or unencrypted Excel exports in an issue.

## Contributions

Bug reports, code review, suggestions, and pull requests are welcome. Please discuss substantial changes in an issue before starting work.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).

---

Built with the goal of making password management simpler and more accessible.
