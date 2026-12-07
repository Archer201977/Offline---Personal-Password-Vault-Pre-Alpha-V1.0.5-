# Personal Password Vault

**Application Version:** 1.0.5  
**Development Build:** V8.7.2  
**Release Stage:** Pre-Alpha

**OS:** Windows 11 / MAC (Planned)

**A simple, offline password manager for Windows.**

## ⬇️ Download for Windows

**[DOWNLOAD PERSONAL PASSWORD VAULT – WINDOWS ZIP](https://github.com/Archer201977/Offline---Personal-Password-Vault-Pre-Alpha-V1.0.5-/releases/tag/v1.0.5-pre-alpha)**

No Python installation required.

1. Download the Windows ZIP package.
2. Extract the complete folder.
3. Open the extracted folder.
4. Run `PersonalPasswordVault.exe`.

> **Please Note:** This is an early development release intended for testing and community feedback. It has not undergone an independent security audit. Do not use it as your only password storage solution.

---

## About the Project

Personal Password Vault is a desktop application designed to help users store and manage their passwords locally, without relying on cloud storage or online accounts.

The project was created with simplicity, privacy, and accessibility in mind, especially for people who want a straightforward way to manage their credentials.

The goal is to provide a simple password management experience without requiring users to create online accounts or depend on cloud-based password storage.

## Features

- **Local Encrypted Storage** – Stores account information in an encrypted local vault.
- **Master Password Protection** – Protects access to your personal vault.
- **Recovery Questions** – Allows users to configure three recovery questions and answers to recover access if they forget their master password.
- **Password Recovery** – Reset the master password using configured recovery answers.
- **Account Management** – Add, edit, delete, and organize saved accounts.
- **Category Management** – Create, rename, and delete custom categories.
- **Password Generator** – Generate passwords for your accounts.
- **Search** – Find saved account information, usernames, categories, and notes.
- **Encrypted Backup and Restore** – Create encrypted vault backups and restore them when needed.
- **Excel Export** – Export account information to an Excel spreadsheet.
- **Clipboard Protection** – Automatically clears copied passwords after 30 seconds, provided the clipboard still contains the copied value.
- **Dark and Light Themes** – Choose your preferred appearance.
- **System Tray Support** – Keep the application accessible from the Windows system tray.
- **Single Instance Protection** – Helps prevent multiple instances of the application from running simultaneously.

<img width="1122" height="752" alt="Untitled-1" src="https://github.com/user-attachments/assets/100b0e5f-df7b-4c87-91dc-3ae74c8eecb8" />
<img width="1122" height="752" alt="Untitled-1" src="https://github.com/user-attachments/assets/2d4db4a7-b9a4-42c6-b07a-000e44cd370d" />
<img width="1122" height="752" alt="Untitled-1" src="https://github.com/user-attachments/assets/a46dff73-e1f4-4f0c-83af-4951c0ee061e" />
<img width="1122" height="752" alt="Untitled-1" src="https://github.com/user-attachments/assets/7dcc4a7b-e31f-4d9d-950a-b1424c32735a" />
<img width="1122" height="752" alt="Untitled-1" src="https://github.com/user-attachments/assets/4212b1a8-7220-4d51-8488-61363ad45f3e" />


## Technology

Built using:

- Python
- PySide6
- Cryptography – AES-256-GCM
- Argon2id – Password-based key derivation
- OpenPyXL – Excel export

## Installation

### Windows Executable

1. Visit the [GitHub Releases page](https://github.com/Archer201977/Offline---Personal-Password-Vault-Pre-Alpha-V1.0.5-/releases).
2. Download `PersonalPasswordVault.zip`.
3. Extract the complete ZIP archive.
4. Open the extracted application folder.
5. Run `PersonalPasswordVault.exe`.

**Important:** Keep the entire extracted application folder together. Do not move or distribute only the executable.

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

The executable and its required files will be generated inside:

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

Your vault data is stored separately from the application installation folder.

### Important Security Reminders

- Keep your master password safe.
- Configure your recovery questions and answers after creating your vault.
- Choose recovery answers that are difficult for others to guess.
- Maintain regular encrypted backups.
- Losing your master password and the ability to complete recovery may result in permanent loss of access to your vault.
- Excel exports contain readable, unencrypted credentials. Store and share them carefully.
- Deleting your vault file permanently removes the locally stored vault unless a backup exists.

## Security Disclaimer

The application uses AES-256-GCM encryption and Argon2id-based key derivation to protect locally stored vault data.

However, this project is still in its Pre-Alpha development stage. It has not undergone an independent security audit, formal penetration testing, or comprehensive third-party security review.

No software should be considered completely secure.

Use this application for testing and experimentation at your own discretion. Keep another secure copy of important credentials until the project has undergone further testing and review.

## Development and Credits

Created and developed by **Archie Valderrosa**, with coding and implementation assistance from OpenAI's ChatGPT.

Development was carried out in collaboration with **OpenAI's ChatGPT**, which assisted with code debugging, troubleshooting, and feature implementation.

Project direction, feature planning, design feedback, testing, and development decisions were provided by Archie.

The project is shared with the intention of making password management simpler and more accessible to everyone.

## Community Contributions

Community feedback, bug reports, suggestions, and contributions are welcome.

If you encounter a problem, please open a GitHub Issue and include:

- Your Windows version.
- The application version.
- Steps to reproduce the problem.
- Any relevant error messages.

**For your security, never include the following in bug reports:**

- Your master password.
- Actual account passwords.
- Recovery answers.
- Your personal `vault.pvlt` file.
- Encrypted personal backups.
- Unencrypted Excel exports containing credentials.

## Support This Project ❤️

Personal Password Vault is an independent community-focused project. Developing, maintaining, testing, and improving software takes time and effort.

If you find this application useful and would like to support its continued development, donations are greatly appreciated.

Your support will help me dedicate more time to:

- Improving the application.
- Fixing bugs and addressing reported issues.
- Developing new features.
- Improving the user experience.
- Working on other projects that may benefit the community.

**Every contribution, no matter how small, makes a difference.**

### Buy Me a Coffee ☕

You can send any amount through PayPal:

**PayPal:** [Support via PayPal](https://www.paypal.com/paypalme/)

Alternatively, you can send support directly to:

**archer201977@gmail.com**

Thank you for trying the application, sharing feedback, reporting issues, and supporting independent development.

Your encouragement helps keep this project moving forward!

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

**Built with the goal of making password management simpler, private, and accessible.**

