# 📝 Python Sticky Notes with Smart Grouping

A feature-rich, desktop sticky note application written in Python using Tkinter. It goes beyond basic text by offering **window snapping**, **group dragging**, **rich text formatting**, and **auto-saving**.

## ✨ Key Features

* **🎨 Custom Themes:** Switch between 6 distinct color themes (Yellow, Blue, Green, Pink, Purple, White).
* **🧲 Smart Snapping & Grouping:** Notes "snap" together when moved close. You can drag a whole group of notes by moving just one.
* **↕️ Roll-Up Mode:** Double-click the title bar to "roll up" the note into a thin bar (shade mode) to save screen space.
* **✍️ Rich Text Support:**
    * **Bold, Italic, Underline**
    * **Text Alignment** (Left, Center, Right)
    * **Smart Bullets** (Press Enter after a bullet to automatically create a new one)
* **🔍 Zoomable Text:** Hold `Ctrl` + `Scroll Wheel` to adjust font size per note.
* **📌 Always on Top:** Toggle individual notes to float above other windows.
* **💾 Auto-Save:** All notes, positions, and content are saved automatically to `sticky_notes_db.json`.

## 🛠️ Built With

* **Python 3.x**
* **Tkinter** (Standard GUI library)
* **JSON** (For local database storage)
* **

## 🚀 Installation

Since this project uses only standard Python libraries, there are no external dependencies to install!

1.  **Ensure you have Python installed**:
    ```bash
    python --version
    ```
2.  **Download the script**: Save the code as `sticky_notes.py` (or your preferred name).
3.  **Run the application**:
    ```bash
    python sticky_notes.py
    ```

## 🖱️ Controls & Usage

| Action | Control |
| :--- | :--- |
| **Move Note** | Click and drag the Title Bar |
| **Resize Note** | Drag the grip handle (bottom-right corner) |
| **Context Menu** | Right-click anywhere on the note |
| **Roll Up / Unroll** | **Double-click** the Title Bar |
| **Zoom Text** | `Ctrl` + `Mouse Wheel` |
| **Add Note** | Click `+` on the title bar |
| **Delete Note** | Click the Trash icon or `X` (or use Context Menu) |

### Context Menu Options (Right-Click)
* **Formatting:** Change text style (Bold/Italic/Underline) and Alignment.
* **Color:** Change the background color of the specific note.
* **Lock to Group:** Toggle if the note should stick to others when moved.
* **Always on Top:** Keep the note visible over other apps.
* **Export:** Save the current note (or the whole group) to a `.txt` file.

## 📂 Project Structure

```text
├── sticky_notes.py       # The main application script
├── sticky_notes_db.json  # Auto-generated file where your notes live
└── README.md             # This documentation
```

## ⚠️ Troubleshooting

Notes disappeared? Check if sticky_notes_db.json exists in the same folder. If the file is corrupted, deleting it will reset the app (but you will lose your notes).

Linux Users: If you get an error about tkinter not being found, you may need to install it separately: sudo apt-get install python3-tk

📜 License
Free to use and modify for personal or educational purposes.

## 🙏 Acknowledgments

* **Gemini (Google)** - For assistance with code logic, debugging, and documentation generation.
* **Open Source Community** - For the Tkinter documentation and examples.
