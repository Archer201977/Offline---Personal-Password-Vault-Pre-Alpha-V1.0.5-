# Personal Password Vault

**Application Version:** 1.0.5  
**Development Build:** V8.7.2  
**Release Stage:** Pre-Alpha

**A simple, offline password manager for Windows.**

Personal Password Vault is a desktop application designed to help users store and manage their passwords locally, without relying on cloud storage or online accounts.

The project was created with simplicity, privacy, and accessibility in mind, especially for people who want a straightforward way to manage their credentials.

> **Project Status: Pre-Alpha**
>
> This application is still under development and is available for early testing and community feedback. It has not undergone an independent security audit. Please do not rely on it as your only password storage solution.

## Features

- **Local Encrypted Storage** – Stores account information in an encrypted local vault.
- **Master Password Protection** – Protects access to your personal vault.
- **Mandatory Recovery Setup** – Requires three recovery questions and answers when setting up a new vault.
- **Password Recovery** – Allows users to reset their master password using configured recovery answers.
- **Account Management** – Add, edit, delete, and organize saved accounts.
- **Category Management** – Create, rename, and delete categories.
- **Password Generator** – Generate passwords for your accounts.
- **Search** – Find saved account information and notes.
- **Encrypted Backup and Restore** – Create encrypted vault backups and restore them when needed.
- **Excel Export** – Export account information to an Excel spreadsheet.
- **Dark and Light Themes** – Choose your preferred appearance.
- **System Tray Support** – Keep the application accessible from the Windows system tray.

## Technology

Built using:

- Python
- PySide6
- Cryptography (AES-256-GCM)
- Argon2id
- OpenPyXL

## Installation

### Windows Executable

1. Visit the GitHub Releases section.
2. Download the Windows ZIP package.
3. Extract the complete ZIP archive.
4. Open the extracted folder.
5. Run `PersonalPasswordVault.exe`.

Keep the entire extracted application folder together. Do not distribute or move only the executable.

### Run from Source

Requirements:

- Python 3.13 or compatible version
- pip

Install dependencies:

```powershell
py -m pip install -r requirements.txt
```

Run the application:

```powershell
py main.py
```

### Build the Windows Executable

Install PyInstaller:

```powershell
py -m pip install pyinstaller
```

Build:

```powershell
py -m PyInstaller --noconfirm --clean --windowed --onedir --name PersonalPasswordVault --add-data "vault_icon.png;." --icon vault_icon.ico main.py
```

The executable will be generated inside:

```text
dist/PersonalPasswordVault/
```

Distribute the entire `PersonalPasswordVault` folder as a ZIP archive.

## Storage and Privacy

The application stores its encrypted vault locally in the Windows user profile:

```text
%USERPROFILE%\.personal_password_vault\vault.pvlt
```

The application is designed for local storage and does not require cloud synchronization.

**Important:**

- Keep your master password safe.
- Configure your recovery questions carefully.
- Choose recovery answers that are difficult for others to guess.
- Maintain regular encrypted backups.
- Losing your master password and the ability to complete recovery may result in permanent loss of access to your vault.
- Excel exports contain readable, unencrypted credentials. Store and share them carefully.
- Deleting your vault file permanently removes the locally stored vault unless a backup exists.

## Security Disclaimer

The application uses AES-256-GCM encryption and Argon2id-based key derivation.

However, this project is still in Pre-Alpha and has not undergone an independent security audit or formal penetration testing.

No software should be considered completely secure.

Use this application for testing and experimentation at your own discretion. Keep another secure copy of important credentials until the project has undergone further testing and review.

## Development and Credits

This project was initiated and directed by **Archie Valderrosa**.

Development was carried out in collaboration with **OpenAI's ChatGPT**, which assisted with code generation, debugging, troubleshooting, and feature implementation.

Project direction, feature planning, design feedback, testing, and development decisions were provided by Archie.

## Community Contributions

Community feedback, bug reports, suggestions, and contributions are welcome.

If you encounter a problem, please open a GitHub Issue and include:

- Your Windows version.
- The application version.
- Steps to reproduce the problem.
- Any relevant error messages.

**For your security, never include:**

- Your master password.
- Actual account passwords.
- Recovery answers.
- Your personal `vault.pvlt` file.
- Unencrypted Excel exports containing credentials.

## Support This Project ❤️

If you find Personal Password Vault useful and would like to support its continued development, donations are greatly appreciated.

Your support will help me dedicate more time to improving the application, fixing bugs, adding features, and working on other community-focused projects.

**Every contribution, no matter how small, makes a difference.**

You can send your support through PayPal:

**PayPal:** archer201977@gmail.com

Thank you for trying the application, sharing feedback, and supporting independent development. Your encouragement helps keep this project moving forward!

## License

This project is licensed under the MIT License. See the `LICENSE` file.

---

**Built with the goal of making password management simpler, private, and accessible.**
