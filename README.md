# SecureVault 🔐

A production-quality desktop application for secure file encryption and decryption using modern cryptography.

![SecureVault](resources/screenshot_placeholder.png)

---

## Features

| Feature | Details |
|---|---|
| **Encryption** | AES-256-GCM (authenticated encryption) |
| **Key Derivation** | Argon2id (RFC 9106, 64 MiB memory, 3 iterations) |
| **File Types** | ANY file type (operates on raw bytes) |
| **Batch Mode** | Encrypt/decrypt multiple files at once |
| **Drag & Drop** | Drop files directly onto the window |
| **Compression** | Optional gzip compression before encryption |
| **Secure Delete** | Multi-pass overwrite before deletion |
| **Password Generator** | 24-char cryptographically secure passwords |
| **Password Strength** | Real-time strength meter (entropy-based) |
| **Session History** | In-memory operation log (never written to disk) |
| **Cross-platform** | Linux · Windows · macOS |

---

## Cryptography Details

### Key Derivation — Argon2id
- **Algorithm**: Argon2id (hybrid of Argon2i + Argon2d)
- **Memory**: 64 MiB per derivation
- **Iterations**: 3
- **Parallelism**: 4 threads
- **Output**: 256-bit key

### Encryption — AES-256-GCM
- **Key size**: 256 bits
- **Nonce**: 96-bit random per file
- **Authentication tag**: 128 bits (prevents tampering)
- **Salt**: 128-bit random per file (stored in header)

### File Format (`.enc`)
```
Offset  Size   Field
------  ----   -----
0       4      Magic: 0x53564356 ("SVCV")
4       1      Version: 0x01
5       16     Salt (random, Argon2 input)
21      12     Nonce (random, AES-GCM input)
33      1      Compressed flag (0x01 = gzip)
34      2      Filename length (uint16, big-endian)
36      N      Original filename (UTF-8)
36+N    8      Ciphertext length (uint64, big-endian)
44+N    M      Ciphertext + GCM authentication tag
```

---

## Installation

### Prerequisites

- Python 3.12 or newer
- pip

### Linux / macOS

```bash
# Clone / download the project
cd "Secure Vault"

# Create a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

### Windows

```powershell
cd "Secure Vault"

python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt
python main.py
```

### Linux – System dependencies (if PyQt6 fails)

```bash
sudo apt install python3-dev libgl1 libglib2.0-0
pip install -r requirements.txt
```

---

## Running Tests

```bash
# From the project root (with venv active)
python -m pytest tests/ -v

# Or with unittest directly
python -m unittest tests.test_securevault -v
```

---

## Building a Standalone Executable

### Install PyInstaller

```bash
pip install pyinstaller
```

### Linux / macOS

```bash
pyinstaller --onefile --windowed \
    --name "SecureVault" \
    --add-data "resources:resources" \
    main.py
```

### Windows

```powershell
pyinstaller --onefile --windowed `
    --name "SecureVault" `
    --add-data "resources;resources" `
    main.py
```

The executable will be in `dist/SecureVault` (Linux/macOS) or `dist/SecureVault.exe` (Windows).

---

## Usage Guide

### Encrypting a File

1. Drag and drop a file onto the drop zone **or** click to browse.
2. Enter a strong password in the **Password** field.
3. Re-enter the password in **Confirm Password**.
4. (Optional) Enable **Compress before encryption**.
5. (Optional) Enable **Securely delete original** — this permanently destroys the source file.
6. Click **🔒 Encrypt**.
7. The encrypted file is saved as `<original_name>.<ext>.enc` in the same directory.

### Decrypting a File

1. Select the `.enc` file.
2. Enter the password (no confirmation needed).
3. Click **🔓 Decrypt**.
4. The original file is restored with its original name.

### Batch Operations

1. Switch to the **📦 Batch** tab.
2. Add multiple files by dragging or clicking.
3. Set a shared password.
4. Click **Batch Encrypt** or **Batch Decrypt**.

### Password Generator

Click **🎲 Generate Secure Password** to auto-fill both password fields with a 24-character cryptographically-secure password.

---

## Security Notes

- **Passwords are never stored** — not in memory beyond the operation, not on disk, not in logs.
- **Each file gets unique salt + nonce** — encrypting the same file twice produces different ciphertext.
- **Wrong password = instant failure** — AES-GCM authentication tag verification catches wrong passwords and file tampering.
- **Secure delete caveat** — On SSDs with wear levelling, OS-level overwrite may not reach all physical cells. Full-disk encryption (e.g., LUKS, BitLocker) provides stronger guarantees at rest.

---

## Project Structure

```
Secure Vault/
├── main.py               # Application entry point
├── requirements.txt
├── README.md
│
├── crypto/
│   ├── __init__.py
│   └── engine.py         # Argon2id + AES-256-GCM core
│
├── gui/
│   ├── __init__.py
│   ├── styles.py         # Dark theme stylesheet
│   ├── main_window.py    # Main application window
│   └── workers.py        # Background QThread workers
│
├── utils/
│   ├── __init__.py
│   ├── password_utils.py # Strength analysis & generator
│   └── secure_delete.py  # Multi-pass file overwrite
│
├── tests/
│   ├── __init__.py
│   └── test_securevault.py
│
└── resources/
    └── (icons, screenshots)
```

---

## License

MIT License — see `LICENSE` for details.
