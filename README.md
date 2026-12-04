# FileEncryptor

A desktop application for encrypting and decrypting files with a password. The cryptographic core (AES-192 in CTR mode) is written in C++ and connected to Python via pybind11, the graphical interface is built with CustomTkinter, and the operation history is stored in PostgreSQL.

Coursework project.

## Features

- encryption of any file (up to 350 MiB) into the `.fenc` format and decryption back;
- the key is derived from the password with PBKDF2-HMAC-SHA256 (600,000 iterations, random salt);
- integrity check with HMAC-SHA256: if the password is wrong or the file is corrupted, decryption does not start;
- processing in 1 MB chunks with a progress indicator;
- operation history with filtering by type and sorting by date;
- statistics: number of operations, amount of processed data, average duration.

## Technologies

| Part | Used |
|---|---|
| Crypto core | C++17, own implementation of AES-192 and CTR |
| C++ ↔ Python binding | pybind11 |
| Interface | Python 3.14, CustomTkinter |
| Database | PostgreSQL, psycopg 3 |
| Configuration | python-dotenv (`.env`) |

## Project structure

```
FileEncryptor/
├── cpp/                  # C++ core: AES-192, CTR mode, pybind11 bindings
├── crypto/
│   ├── file_cipher.py    # .fenc format: PBKDF2 + AES-192 CTR + HMAC
│   └── aes_core*.pyd     # built C++ core module
├── database/
│   └── operations.py     # history table, insert, select, statistics
├── gui/                  # application window and its tabs
├── config.py             # file size limit, database parameters
├── main.py               # entry point
└── setup.py              # C++ core build
```

## `.fenc` file format

| Field | Size |
|---|---|
| Signature `FENC` | 4 bytes |
| Format version | 1 byte |
| PBKDF2 salt | 16 bytes |
| CTR nonce | 12 bytes |
| Encrypted data | size of the original file |
| HMAC-SHA256 (header + data) | 32 bytes |

## Installation and running

Requires Windows, Python 3.14 and PostgreSQL.

1. Clone the repository and create a virtual environment:

   ```bash
   git clone https://github.com/sadovnyk/FileEncryptor.git
   cd FileEncryptor
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Create a database and a user in PostgreSQL, copy `.env.example` to `.env` and fill in your connection details:

   ```
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=fileencryptor
   DB_USER=fileencryptor_app
   DB_PASSWORD=change_me
   DB_CONNECT_TIMEOUT=3
   ```

   The `operations` table is created automatically on the first run.

3. Run the application:

   ```bash
   python main.py
   ```

Without an available database, encryption still works, but history and statistics are not saved.

## Building the C++ core

The repository already contains the built module `crypto/aes_core.cp314-win_amd64.pyd`. To rebuild it (for example, for a different Python version), you need Microsoft Visual C++ Build Tools:

```bash
pip install -r requirements-build.txt
python setup.py build_ext --inplace
```
