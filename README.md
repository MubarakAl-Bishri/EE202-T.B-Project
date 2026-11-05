# Title - Team B - 2026 - KAU
# Team Members
## Try to fix your name spelling and push the result so that every one can see it.DO NOT USE A BRANCH FOR THAT, DIRECT PUSH ONLY
- Mubarak Ismail Al-Bishri
- Mohammad Almenhali (fixed)
- Naeif
- Meshal Saud Alharbi
- Abdulrahman Almalki

## 🛠️ Code Quality & Dependency Management

This project uses a unified configuration setup to enforce clean code standards and sync workspace environments across the team. We use **Ruff** for lightning-fast PEP 8 linting and formatting, alongside **uv** to manage packages natively via `pyproject.toml` (replacing legacy `requirements.txt` and `ruff.toml` layouts).

### 🐍 Virtual Environment (`venv`)

Before installing dependencies, create and activate a local Python virtual environment so project packages stay isolated from your global Python installation.

```bash
python3 -m venv .venv
```

Activate it depending on your shell:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

After activation, verify it is active:

```bash
python --version
which python
```

You should see the Python interpreter path pointing to `.venv`.

### 🚀 Quick Start for Team Members

When you first clone this repository, do not use `pip install`. Instead, follow these steps to sync your local environment:

1. **Activate your environment:** Ensure your local virtual environment (`.venv`) is active.
2. **Install the environment manager:** 
   ```bash
   pip install uv
   ```
3. **Sync all dependencies & tools:** Run the sync engine to instantly download core application dependencies and development frameworks (`ruff`, `pre-commit`):
   ```bash
   uv sync
   ```
4. **Register automation hooks:** Initialize the pre-commit script architecture to ensure unformatted code cannot leave your machine:
   ```bash
   pre-commit install
   ```

---

### 🎨 Editor Setup (VS Code Auto-Save)

To ensure your code formats automatically every time you save, confirm you have the official **Ruff** extension by *Astral Software* installed, and ensure your workspace includes a `.vscode/settings.json` file containing:

```json
{
    "[python]": {
        "editor.defaultFormatter": "charliermarsh.ruff",
        "editor.formatOnSave": true,
        "editor.codeActionsOnSave": {
            "source.fixAll.ruff": "explicit",
            "source.organizeImports.ruff": "explicit"
        }
    }
}
```
*Note: Please **uninstall or disable** legacy extensions like `autopep8` or `Black` for Python files to avoid formatting conflicts.*

---

### 📋 Everyday Commands Workflow

#### 1. Code Quality Control
While your editor handles auto-saving, you can scan or clean your entire codebase manually via your terminal at any time:
* **Check and Auto-Fix Rules:** `ruff check --fix .`
* **Enforce Layout Style:** `ruff format .`

#### 2. Managing Dependencies
Do not edit `pyproject.toml` manually or use `pip install`. Use the `uv` CLI to track versions and lock them automatically:
* **Add a production package:** `uv add <package_name>` (e.g., `uv add pandas`)
* **Add a development tool:** `uv add --dev <tool_name>` (e.g., `uv add pytest`)
* **Remove a package safely:** `uv remove <package_name>`
#### 3. Managing UI
* **Convert the Qt Designer form to Python:** `pyuic6 qt_designer/ui.ui -o gui/ui.py`

### 🚧 Future Work

- Add custom physical-keyboard input for the calculator expression field. The field is currently read-only so expressions can only be entered with the on-screen controls; re-enable keyboard text entry after keyboard input is connected to the expression parser.
