import tkinter as tk
from tkinter import font, filedialog, messagebox
import json
import os
import uuid

SAVE_FILE = "sticky_notes_db.json"
SNAP_DISTANCE = 20

# Color Themes (Body, Title Bar)
THEMES = {
    'Yellow': ('#fdfd96', '#e8e866'),
    'Blue':   ('#d4f1f4', '#a3e4d7'),
    'Green':  ('#d5f5e3', '#abebc6'),
    'Pink':   ('#fadbd8', '#f5b7b1'),
    'Purple': ('#e8daef', '#d2b4de'),
    'White':  ('#ffffff', '#e0e0e0')
}

class Note(tk.Toplevel):
    def __init__(self, master, note_id, data):
        super().__init__(master)
        self.note_id = note_id
        self.master_app = master
        
        # --- Load State ---
        self.is_grouped = data.get('is_grouped', True)
        self.is_pinned = data.get('is_pinned', True)
        self.font_size = data.get('font_size', 12)
        
        theme = data.get('theme', 'Yellow')
        self.body_color, self.title_color = THEMES[theme]
        self.current_align = 'left' 

        # --- Window Setup ---
        self.geometry(data.get('geometry', "300x300+100+100"))
        self.overrideredirect(True) 
        self.attributes('-topmost', self.is_pinned)
        self.attributes('-alpha', 0.95)

        self._offsetx = 0
        self._offsety = 0
        self.group_ids = []
        self.is_rolled_up = False
        self.saved_height = 300 # Temp storage for rollup

        self._create_widgets(data.get('content', ''))
        self._setup_tags()

    def _create_widgets(self, content):
        # 1. Title Bar
        self.title_bar = tk.Frame(self, bg=self.title_color, height=30)
        self.title_bar.pack(fill='x', side='top')
        
        # Events
        self.title_bar.bind('<Button-1>', self.start_move)
        self.title_bar.bind('<B1-Motion>', self.drag_group)
        self.title_bar.bind('<Button-3>', self.show_context_menu)
        self.title_bar.bind('<Double-Button-1>', self.toggle_rollup) # Double click to roll up

        # Buttons
        add_btn = tk.Label(self.title_bar, text='+', bg=self.title_color, fg='#555', font=('Arial', 14, 'bold'), cursor="hand2")
        add_btn.pack(side='left', padx=10)
        add_btn.bind('<Button-1>', lambda e: self.master_app.add_note())

        # Exit App Button (X) - Saves and Closes App
        close_btn = tk.Label(self.title_bar, text='X', bg=self.title_color, fg='#555', font=('Arial', 10, 'bold'), cursor="hand2")
        close_btn.pack(side='right', padx=8)
        close_btn.bind('<Button-1>', lambda e: self.master_app.save_and_exit())

        # Delete Note Button (Trash Can)
        del_btn = tk.Label(self.title_bar, text='🗑', bg=self.title_color, fg='#555', font=('Segoe UI', 11), cursor="hand2")
        del_btn.pack(side='right', padx=2)
        del_btn.bind('<Button-1>', self.delete_note)

        # 2. Text Area
        self.text_area = tk.Text(self, bg=self.body_color, fg='#333', font=("Segoe UI", self.font_size), relief='flat', padx=10, pady=10, undo=True)
        self.text_area.pack(fill='both', expand=True)
        self.text_area.insert("1.0", content)
        
        self.text_area.bind('<KeyRelease>', self.handle_key_release)
        self.text_area.bind('<Button-3>', self.show_context_menu)
        self.text_area.bind('<Return>', self.handle_enter_key) # Smart Bullets
        self.text_area.bind('<Key>', self._enforce_alignment)
        self.text_area.bind('<ButtonRelease-1>', self.check_cursor_alignment)
        
        # Zoom with Ctrl+Wheel
        self.text_area.bind('<Control-MouseWheel>', self.change_font_size)

        # 3. Resize Grip
        self.grip = tk.Label(self, text="◢", bg=self.body_color, fg="#bbb", cursor="sizing")
        self.grip.place(relx=1.0, rely=1.0, anchor="se")
        self.grip.bind("<Button-1>", self.start_resize)
        self.grip.bind("<B1-Motion>", self.perform_resize)
        self.grip.bind("<ButtonRelease-1>", self.save_content)

        # 4. Context Menu construction
        self.build_context_menu()

    def build_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0)
        
        # Formatting
        fmt_menu = tk.Menu(self.context_menu, tearoff=0)
        fmt_menu.add_command(label="Bold", command=lambda: self.apply_format("bold"))
        fmt_menu.add_command(label="Italic", command=lambda: self.apply_format("italic"))
        fmt_menu.add_command(label="Underline", command=lambda: self.apply_format("underline"))
        fmt_menu.add_separator()
        
        # --- Alignment ---
        align_menu = tk.Menu(fmt_menu, tearoff=0)
        align_menu.add_command(label="Left", command=lambda: self.set_alignment("left"))
        align_menu.add_command(label="Center", command=lambda: self.set_alignment("center"))
        align_menu.add_command(label="Right", command=lambda: self.set_alignment("right"))
        fmt_menu.add_cascade(label="Alignment", menu=align_menu)
        # ----------------------

        fmt_menu.add_separator()
        fmt_menu.add_command(label="• Bullet List", command=self.insert_bullet)
        self.context_menu.add_cascade(label="Formatting", menu=fmt_menu)

        # Colors
        color_menu = tk.Menu(self.context_menu, tearoff=0)
        for name in THEMES:
            color_menu.add_command(label=name, command=lambda n=name: self.change_color(n))
        self.context_menu.add_cascade(label="Color", menu=color_menu)

        self.context_menu.add_separator()
        
        # Toggles
        self.group_var = tk.BooleanVar(value=self.is_grouped)
        self.context_menu.add_checkbutton(label="Lock to Group", onvalue=True, offvalue=False, variable=self.group_var, command=self.toggle_grouping)

        self.pin_var = tk.BooleanVar(value=self.is_pinned)
        self.context_menu.add_checkbutton(label="Always on Top", onvalue=True, offvalue=False, variable=self.pin_var, command=self.toggle_pin)

        self.context_menu.add_separator()
        
        # Actions
        self.context_menu.add_command(label="Save Note to File...", command=lambda: self.export_text(single=True))
        self.context_menu.add_command(label="Save Group to File...", command=lambda: self.export_text(single=False))
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Exit Application", command=lambda: self.master_app.save_and_exit())
        self.context_menu.add_command(label="Delete Note (Permanent)", command=self.delete_note, foreground="red")
        self.context_menu.add_command(label="Close Whole Group", command=self.delete_group, foreground="red")

    def _setup_tags(self):
        # Configure font styles
        current_font = font.Font(font=self.text_area['font'])
        
        bold_font = current_font.copy()
        bold_font.configure(weight="bold")
        self.text_area.tag_configure("bold", font=bold_font)

        italic_font = current_font.copy()
        italic_font.configure(slant="italic")
        self.text_area.tag_configure("italic", font=italic_font)

        self.text_area.tag_configure("underline", underline=True)
		
		# --- Alignment Tags ---
        self.text_area.tag_configure("left", justify='left')
        self.text_area.tag_configure("center", justify='center')
        self.text_area.tag_configure("right", justify='right')

    def set_alignment(self, align_type):
        """Sets the alignment for selection OR future typing."""
        self.current_align = align_type # Remember preference
        
        try:
            # Case 1: User has highlighted text
            start = "sel.first"
            end = "sel.last"
            self.text_area.index(start) 
        except tk.TclError:
            # Case 2: No selection -> Apply to current line immediately
            start = "insert linestart"
            end = "insert lineend + 1c"

        # Remove conflicting tags
        for tag in ["left", "center", "right"]:
            self.text_area.tag_remove(tag, start, end)
        
        # Apply new alignment
        self.text_area.tag_add(align_type, start, end)
        self.save_content()

    def _enforce_alignment(self, event):
        """Ensures that as you type, the current alignment preference is applied."""
        # We use 'after' to let the character appear first, then tag it
        self.after(1, lambda: self._apply_align_tag())

    def _apply_align_tag(self):
        # Apply the current preference to the current line
        start = "insert linestart"
        end = "insert lineend + 1c"
        
        # Remove old tags to ensure no conflicts
        for tag in ["left", "center", "right"]:
            self.text_area.tag_remove(tag, start, end)
        self.text_area.tag_add(self.current_align, start, end)

    def check_cursor_alignment(self, event=None):
        """Updates internal alignment state based on cursor position."""
        tags = self.text_area.tag_names("insert")
        if "right" in tags:
            self.current_align = "right"
        elif "center" in tags:
            self.current_align = "center"
        else:
            self.current_align = "left"

    def handle_key_release(self, event):
        """Combined handler for KeyRelease."""
        self.check_cursor_alignment(event)
        self.save_content(event)

    # --- Smart Features ---
    def handle_enter_key(self, event):
        # Get current line text
        current_index = self.text_area.index("insert")
        line_index = current_index.split(".")[0]
        line_text = self.text_area.get(f"{line_index}.0", f"{line_index}.end")

        if "•" in line_text:
            # If line is JUST a bullet (and spaces), end the list
            if line_text.strip() == "•":
                # Delete the bullet line and insert a normal newline
                self.text_area.delete(f"{line_index}.0", f"{line_index}.end")
                return None # Allow default Enter to happen now
            
            # If line has text, add a new bullet on next line
            self.text_area.insert("insert", "\n • ")
            return "break" # Stop default Enter behavior
        
        return None # Default behavior

    def change_font_size(self, event):
        # Respond to Ctrl+Scroll
        if event.delta > 0:
            self.font_size += 1
        else:
            self.font_size = max(8, self.font_size - 1)
        
        # Update Font
        new_font = ("Segoe UI", self.font_size)
        self.text_area.configure(font=new_font)
        self.master_app.update_note_meta(self.note_id, 'font_size', self.font_size)
        self._setup_tags() # Re-setup bold/italic with new size

    def toggle_rollup(self, event):
        if self.is_rolled_up:
            # Expand
            self.geometry(f"{self.winfo_width()}x{self.saved_height}")
            self.text_area.pack(fill='both', expand=True)
            self.grip.place(relx=1.0, rely=1.0, anchor="se")
            self.is_rolled_up = False
        else:
            # Roll up
            self.saved_height = self.winfo_height()
            self.text_area.pack_forget() # Hide text
            self.grip.place_forget() # Hide grip
            self.geometry(f"{self.winfo_width()}x30") # Height of title bar
            self.is_rolled_up = True

    # --- Standard Logic ---
    def show_context_menu(self, event):
        self.context_menu.tk_popup(event.x_root, event.y_root)

    def apply_format(self, tag):
        try:
            self.text_area.tag_add(tag, "sel.first", "sel.last")
            self.save_content()
        except tk.TclError: pass

    def insert_bullet(self):
        self.text_area.insert("insert", " • ")

    def change_color(self, theme_name):
        b_color, t_color = THEMES[theme_name]
        self.configure(bg=b_color)
        self.text_area.configure(bg=b_color)
        self.grip.configure(bg=b_color)
        self.title_bar.configure(bg=t_color)
        for w in self.title_bar.winfo_children(): w.configure(bg=t_color)
        
        self.body_color = b_color
        self.title_color = t_color
        self.master_app.update_note_meta(self.note_id, 'theme', theme_name)

    def toggle_grouping(self):
        self.is_grouped = self.group_var.get()
        self.master_app.update_note_meta(self.note_id, 'is_grouped', self.is_grouped)

    def toggle_pin(self):
        self.is_pinned = self.pin_var.get()
        self.attributes('-topmost', self.is_pinned)
        self.master_app.update_note_meta(self.note_id, 'is_pinned', self.is_pinned)

    def export_text(self, single=True):
        content = ""
        if single:
            content = self.text_area.get("1.0", "end-1c")
        else:
            group = self.master_app.find_connected_group(self.note_id)
            for nid in group:
                note_content = self.master_app.get_note_content(nid)
                content += f"--- Note ---\n{note_content}\n\n"
        
        fp = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text Files", "*.txt")])
        if fp:
            with open(fp, 'w') as f: f.write(content)

    def delete_group(self):
        group = self.master_app.find_connected_group(self.note_id)
        count = len(group)
        if count > 1:
            if not messagebox.askyesno("Delete Group", f"Delete all {count} notes in this group?"):
                return
        self.master_app.delete_group_list(group)

    # --- Move & Resize ---
    def start_move(self, event):
        self._offsetx = event.x
        self._offsety = event.y
        self.lift()
        if self.is_grouped:
            self.group_ids = self.master_app.find_connected_group(self.note_id)
        else:
            self.group_ids = [self.note_id]

    def drag_group(self, event):
        cur_x = self.winfo_pointerx() - self._offsetx
        cur_y = self.winfo_pointery() - self._offsety
        dx = cur_x - self.winfo_x()
        dy = cur_y - self.winfo_y()

        self.master_app.move_group(self.group_ids, dx, dy)
        
        if self.is_grouped and not self.is_rolled_up:
            lx, ly = self.winfo_x(), self.winfo_y()
            sx, sy = self.master_app.check_snap(self.note_id, lx, ly, self.winfo_width(), self.winfo_height(), exclude_ids=self.group_ids)
            if sx != lx or sy != ly:
                self.master_app.move_group(self.group_ids, sx - lx, sy - ly)

    def start_resize(self, event):
        self._resize_start_x = event.x_root
        self._resize_start_y = event.y_root
        self._start_width = self.winfo_width()
        self._start_height = self.winfo_height()

    def perform_resize(self, event):
        delta_x = event.x_root - self._resize_start_x
        delta_y = event.y_root - self._resize_start_y
        new_w = max(150, self._start_width + delta_x)
        new_h = max(150, self._start_height + delta_y)
        self.geometry(f"{new_w}x{new_h}")

    def save_content(self, event=None):
        if not self.is_rolled_up: # Don't save geometry if rolled up (would save height as 30)
             self.master_app.update_note_content(self.note_id, self.text_area.get("1.0", "end-1c"), self.geometry())

    def delete_note(self, event):
        if messagebox.askyesno("Delete", "Delete this note permanently?"):
            self.master_app.delete_note(self.note_id)
            self.destroy()

class StickyApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.withdraw()
        self.notes_data = {}
        self.active_notes = {}
        self.load_notes()

    def load_notes(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, 'r') as f: self.notes_data = json.load(f)
            except: self.notes_data = {}
        if not self.notes_data: self.add_note()
        else:
            for nid, data in self.notes_data.items(): self.spawn_note(nid, data)

    def add_note(self):
        new_id = str(uuid.uuid4())
        geo = "300x300+150+150"
        data = {'content': '', 'geometry': geo, 'theme': 'Yellow', 'is_grouped': True, 'is_pinned': True, 'font_size': 12}
        self.notes_data[new_id] = data
        self.spawn_note(new_id, data)
        self.save_to_disk()

    def spawn_note(self, note_id, data):
        self.active_notes[note_id] = Note(self, note_id, data)

    def update_note_content(self, note_id, content, geometry):
        if note_id in self.notes_data:
            self.notes_data[note_id]['content'] = content
            self.notes_data[note_id]['geometry'] = geometry
            self.save_to_disk()

    def update_note_meta(self, note_id, key, value):
        if note_id in self.notes_data:
            self.notes_data[note_id][key] = value
            self.save_to_disk()

    def get_note_content(self, note_id):
        if note_id in self.active_notes: return self.active_notes[note_id].text_area.get("1.0", "end-1c")
        return ""

    def delete_note(self, note_id):
        if note_id in self.notes_data: del self.notes_data[note_id]
        if note_id in self.active_notes: del self.active_notes[note_id]
        self.save_to_disk()
        if not self.notes_data: self.destroy()

    def delete_group_list(self, group_ids):
        for nid in group_ids:
            if nid in self.active_notes:
                self.active_notes[nid].destroy()
                del self.active_notes[nid]
            if nid in self.notes_data:
                del self.notes_data[nid]
        self.save_to_disk()
        if not self.notes_data: self.destroy()

    def save_and_exit(self):
        self.save_to_disk()
        self.destroy()

    def save_to_disk(self):
        for nid, win in self.active_notes.items():
             if nid in self.notes_data and not win.is_rolled_up:
                 self.notes_data[nid]['geometry'] = win.geometry()
        with open(SAVE_FILE, 'w') as f: json.dump(self.notes_data, f)

    def find_connected_group(self, start_id, found_ids=None):
        if found_ids is None: found_ids = set()
        found_ids.add(start_id)
        current = self.active_notes[start_id]
        if not current.is_grouped: return list(found_ids)

        cx, cy, cw, ch = current.winfo_x(), current.winfo_y(), current.winfo_width(), current.winfo_height()
        for other_id, other in self.active_notes.items():
            if other_id in found_ids or not other.is_grouped: continue
            ox, oy, ow, oh = other.winfo_x(), other.winfo_y(), other.winfo_width(), other.winfo_height()
            dist = SNAP_DISTANCE + 5
            h_overlap = not (cx + cw + dist < ox or ox + ow + dist < cx)
            v_overlap = not (cy + ch + dist < oy or oy + oh + dist < cy)
            if h_overlap and v_overlap: self.find_connected_group(other_id, found_ids)
        return list(found_ids)

    def move_group(self, group_ids, dx, dy):
        for nid in group_ids:
            if nid in self.active_notes:
                win = self.active_notes[nid]
                win.geometry(f"+{win.winfo_x() + dx}+{win.winfo_y() + dy}")

    def check_snap(self, current_id, x, y, w, h, exclude_ids=[]):
        snap_threshold = SNAP_DISTANCE
        final_x, final_y = x, y
        for other_id, other in self.active_notes.items():
            if other_id == current_id or other_id in exclude_ids or not other.is_grouped: continue
            ox, oy, ow, oh = other.winfo_x(), other.winfo_y(), other.winfo_width(), other.winfo_height()
            if abs(x - (ox + ow)) < snap_threshold: final_x = ox + ow + 5
            elif abs((x + w) - ox) < snap_threshold: final_x = ox - w - 5
            elif abs(x - ox) < snap_threshold: final_x = ox
            if abs(y - (oy + oh)) < snap_threshold: final_y = oy + oh + 5
            elif abs((y + h) - oy) < snap_threshold: final_y = oy - h - 5
            elif abs(y - oy) < snap_threshold: final_y = oy
        return final_x, final_y

if __name__ == "__main__":
    app = StickyApp()
    app.mainloop()