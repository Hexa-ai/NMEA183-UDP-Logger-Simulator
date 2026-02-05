import tkinter as tk
from tkinter import ttk, scrolledtext
import time
import threading
from src.nmea_utils import NMEAGenerator
from src.udp_sender import UDPSender
from src.udp_listener import UDPListener
from PIL import Image, ImageTk

class NMEAFrameControl(ttk.LabelFrame):
    def __init__(self, parent, title, generator_func, default_talker, fields_config, icon_path=None):
        super().__init__(parent, text=title)
        self.generator_func = generator_func
        self.fields_config = fields_config
        self.vars = {}
        
        # Main layout: Icon (Left) | Controls (Right)
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="x", padx=5, pady=5)
        
        # Icon Frame
        if icon_path:
            try:
                # Load and Resize Image using Pillow
                pil_image = Image.open(icon_path)
                pil_image = pil_image.resize((64, 64), Image.LANCZOS)
                self.icon_image = ImageTk.PhotoImage(pil_image)
                
                icon_label = ttk.Label(main_frame, image=self.icon_image)
                icon_label.pack(side="left", padx=(0, 10), anchor="n")
            except Exception as e:
                print(f"Failed to load icon {icon_path}: {e}")
        
        # Content Frame
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(side="left", fill="x", expand=True)

        # Header: Enable, Talker ID, Frequency
        header_frame = ttk.Frame(content_frame)
        header_frame.pack(fill="x", padx=5, pady=2)
        
        self.enabled_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(header_frame, text="Enable", variable=self.enabled_var).pack(side="left")
        
        ttk.Label(header_frame, text="Talker:").pack(side="left", padx=(10, 2))
        self.talker_var = tk.StringVar(value=default_talker)
        ttk.Entry(header_frame, textvariable=self.talker_var, width=4).pack(side="left")
        
        ttk.Label(header_frame, text="Freq (Hz):").pack(side="left", padx=(10, 2))
        self.freq_var = tk.DoubleVar(value=1.0)
        ttk.Entry(header_frame, textvariable=self.freq_var, width=5).pack(side="left")
        
        # Fields
        fields_frame = ttk.Frame(content_frame)
        fields_frame.pack(fill="x", padx=5, pady=5)
        
        for i, (arg_name, label_text, widget_type, default_val, extras) in enumerate(fields_config):
            ttk.Label(fields_frame, text=label_text).grid(row=i, column=0, sticky="w", padx=5)
            
            if widget_type == "float":
                var = tk.DoubleVar(value=default_val)
                self.vars[arg_name] = var
                # Scale and Entry
                if extras and "min" in extras and "max" in extras:
                    cmd = lambda v, n=arg_name: self.vars[n].set(round(float(v), 2))
                    s = ttk.Scale(fields_frame, from_=extras["min"], to=extras["max"], command=cmd)
                    s.set(default_val)
                    s.grid(row=i, column=1, sticky="ew", padx=5)
                    ttk.Entry(fields_frame, textvariable=var, width=8).grid(row=i, column=2, padx=5)
                else:
                    ttk.Entry(fields_frame, textvariable=var, width=8).grid(row=i, column=1, padx=5)
                    
            elif widget_type == "enum":
                var = tk.StringVar(value=default_val)
                self.vars[arg_name] = var
                cb = ttk.Combobox(fields_frame, textvariable=var, values=extras["values"], width=5, state="readonly")
                cb.grid(row=i, column=1, sticky="w", padx=5)
            
            elif widget_type == "time":
                var = tk.StringVar(value=default_val)
                self.vars[arg_name] = var
                ttk.Entry(fields_frame, textvariable=var, width=12).grid(row=i, column=1, sticky="w", padx=5)
                if extras.get("auto_update"):
                     self.vars[arg_name].auto = True # marker

        self.last_sent_time = 0

    def get_frame(self):
        # Gather args
        kwargs = {"talker_id": self.talker_var.get()}
        for arg_name, var in self.vars.items():
            if hasattr(var, 'auto') and var.auto:
                # Update time if auto
                 current_time = time.strftime("%H%M%S.00", time.gmtime())
                 var.set(current_time)
            kwargs[arg_name] = var.get()
        return self.generator_func(**kwargs)

class SimulatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("NMEA 0183 UDP Simulator")
        self.geometry("800x700")
        
        self.sender = None
        self.listener = None
        self.is_running = False
        
        # --- Connection Setup ---
        conn_frame = ttk.LabelFrame(self, text="Connection Parameters")
        conn_frame.pack(fill="x", padx=10, pady=5)

        # Mode Selection
        ttk.Label(conn_frame, text="Mode:").pack(side="left", padx=5)
        self.mode_var = tk.StringVar(value="Sender")
        self.mode_combo = ttk.Combobox(conn_frame, textvariable=self.mode_var, values=["Sender", "Receiver"], state="readonly", width=10)
        self.mode_combo.pack(side="left", padx=5)
        self.mode_combo.bind("<<ComboboxSelected>>", self.on_mode_change)
        
        ttk.Label(conn_frame, text="IP:").pack(side="left", padx=5)
        self.ip_var = tk.StringVar(value="127.0.0.1")
        ttk.Entry(conn_frame, textvariable=self.ip_var, width=15).pack(side="left", padx=5)
        
        ttk.Label(conn_frame, text="Port:").pack(side="left", padx=5)
        self.port_var = tk.IntVar(value=10110)
        ttk.Entry(conn_frame, textvariable=self.port_var, width=6).pack(side="left", padx=5)
        
        self.btn_start = ttk.Button(conn_frame, text="Start", command=self.toggle_connection)
        self.btn_start.pack(side="left", padx=20)
        
        # --- Main Layout ---
        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Left: Controls (Scrollable)
        controls_frame_container = ttk.Frame(paned)
        paned.add(controls_frame_container, weight=1)
        
        canvas = tk.Canvas(controls_frame_container)
        scrollbar = ttk.Scrollbar(controls_frame_container, orient="vertical", command=canvas.yview)
        self.scrollable_frame = ttk.Frame(canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Right: Logs
        log_frame = ttk.LabelFrame(paned, text="Output Log")
        paned.add(log_frame, weight=1)
        
        # Log Controls (Checkboxes)
        log_controls_frame = ttk.Frame(log_frame)
        log_controls_frame.pack(fill="x", padx=5, pady=2)
        
        self.record_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(log_controls_frame, text="Record to file", variable=self.record_var).pack(side="left")
        
        self.filename_var = tk.StringVar(value="received_data.txt")
        ttk.Entry(log_controls_frame, textvariable=self.filename_var, width=20).pack(side="left", padx=5)
        
        ttk.Button(log_controls_frame, text="Clear", command=self.clear_log).pack(side="left", padx=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=20, width=50, state="disabled")
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)
        
        # --- Initialize Frame Controls ---
        self.frame_controls = []
        self.init_frame_controls()
        
        # --- Start Loop ---
        self.after(50, self.server_loop)

    def log(self, text):
        self.log_text.config(state="normal")
        self.log_text.insert("end", text + "\n")
        self.log_text.see("end")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")

    def on_mode_change(self, event=None):
        mode = self.mode_var.get()
        if mode == "Receiver":
            self.ip_var.set("0.0.0.0")
            # Disable frame controls
            for fc in self.frame_controls:
                self.set_state_recursive(fc, "disabled")
        else:
            self.ip_var.set("127.0.0.1")
            # Enable frame controls
            for fc in self.frame_controls:
                self.set_state_recursive(fc, "normal")

    def set_state_recursive(self, widget, state):
        try:
            widget.configure(state=state)
        except tk.TclError:
            pass
        
        for child in widget.winfo_children():
            self.set_state_recursive(child, state)

    def toggle_connection(self):
        if self.mode_var.get() == "Sender":
            self.toggle_sender()
        else:
            self.toggle_listener()

    def toggle_sender(self):
        if not self.is_running:
            try:
                self.sender = UDPSender(self.ip_var.get(), self.port_var.get())
                self.is_running = True
                self.btn_start.config(text="Stop Sending")
                self.mode_combo.config(state="disabled")
                self.log(f"Started sending to {self.ip_var.get()}:{self.port_var.get()}")
            except Exception as e:
                self.log(f"Error starting sender: {e}")
        else:
            self.stop_sender()

    def stop_sender(self):
        self.is_running = False
        if self.sender:
            self.sender.close()
            self.sender = None
        self.btn_start.config(text="Start")
        self.mode_combo.config(state="readonly")
        self.log("Sender stopped.")
    
    def toggle_listener(self):
        if not self.is_running:
            try:
                self.listener = UDPListener(self.ip_var.get(), self.port_var.get(), self.on_data_received)
                self.listener.start()
                self.is_running = True
                self.btn_start.config(text="Stop Listening")
                self.mode_combo.config(state="disabled")
                self.log(f"Started listening on {self.ip_var.get()}:{self.port_var.get()}")
            except Exception as e:
                self.log(f"Error starting listener: {e}")
        else:
            self.stop_listener()

    def stop_listener(self):
        self.is_running = False
        if self.listener:
            self.listener.stop()
            self.listener = None
        self.btn_start.config(text="Start")
        self.mode_combo.config(state="readonly")
        self.log("Listener stopped.")

    def on_data_received(self, data, addr):
        # Schedule GUI update in main thread
        self.after(0, lambda: self.handle_received_data(data))

    def handle_received_data(self, data):
        self.log(f"<- {data}")
        if self.record_var.get():
            try:
                with open(self.filename_var.get(), "a") as f:
                    f.write(f"{data}\n")
            except Exception as e:
                print(f"Error writing to file: {e}")

    # Old renamed for compatibility if needed, but not used anymore
    def toggle_server(self): 
        self.toggle_connection()

    def server_loop(self):
        if self.is_running and self.sender:
            now = time.time()
            for fc in self.frame_controls:
                if fc.enabled_var.get():
                    freq = fc.freq_var.get()
                    if freq <= 0: continue
                    interval = 1.0 / freq
                    
                    if now - fc.last_sent_time >= interval:
                        frame = fc.get_frame()
                        if self.sender.send(frame):
                             # Show in log (maybe limit length/frequency to avoid spam?)
                             # For now, just log everything as requested ("Visualisation des données envoyées")
                             self.log(f"-> {frame.strip()}")
                        fc.last_sent_time = now
        
        self.after(20, self.server_loop)

    def init_frame_controls(self):
        # Define configurations
        
        # MWV
        mwv_fields = [
            ("angle", "Wind Angle", "float", 45.0, {"min": 0, "max": 359}),
            ("reference", "Ref (R/T)", "enum", "R", {"values": ["R", "T"]}),
            ("speed", "Wind Speed", "float", 10.0, {"min": 0, "max": 100}),
            ("unit", "Unit", "enum", "N", {"values": ["N", "K", "M"]}),
            ("status", "Status", "enum", "A", {"values": ["A", "V"]}),
        ]
        self.frame_controls.append(NMEAFrameControl(self.scrollable_frame, "MWV - Wind Speed/Angle", NMEAGenerator.mwv, "WI", mwv_fields, icon_path="assets/icon_wind.png"))
        
        # VBW
        vbw_fields = [
            ("long_water", "Long. Speed (Water)", "float", 5.0, {"min": -20, "max": 50}),
            ("trans_water", "Trans. Speed (Water)", "float", 0.0, {"min": -20, "max": 20}),
            ("long_ground", "Long. Speed (Ground)", "float", 5.5, {"min": -20, "max": 50}),
            ("trans_ground", "Trans. Speed (Ground)", "float", 0.2, {"min": -20, "max": 20}),
        ]
        self.frame_controls.append(NMEAFrameControl(self.scrollable_frame, "VBW - Dual Ground/Water Speed", NMEAGenerator.vbw, "GP", vbw_fields, icon_path="assets/icon_speed.png"))

        # DPT
        dpt_fields = [
            ("depth", "Depth (m)", "float", 20.5, {"min": 0, "max": 5000}),
            ("offset", "Offset (m)", "float", 0.0, {"min": -10, "max": 10}),
        ]
        self.frame_controls.append(NMEAFrameControl(self.scrollable_frame, "DPT - Depth", NMEAGenerator.dpt, "SD", dpt_fields, icon_path="assets/icon_depth.png"))

        # DBT
        dbt_fields = [
            ("depth_meters", "Depth (m)", "float", 20.5, {"min": 0, "max": 5000}),
        ]
        self.frame_controls.append(NMEAFrameControl(self.scrollable_frame, "DBT - Depth Below Transducer", NMEAGenerator.dbt, "SD", dbt_fields, icon_path="assets/icon_depth.png"))

        # HDT
        hdt_fields = [
            ("heading", "Heading True", "float", 180.0, {"min": 0, "max": 359}),
        ]
        self.frame_controls.append(NMEAFrameControl(self.scrollable_frame, "HDT - Heading True", NMEAGenerator.hdt, "HE", hdt_fields, icon_path="assets/icon_heading.png"))

        # THS
        ths_fields = [
            ("heading", "Heading True", "float", 180.0, {"min": 0, "max": 359}),
            ("status", "Status", "enum", "A", {"values": ["A", "E", "M", "S", "V"]}),
        ]
        self.frame_controls.append(NMEAFrameControl(self.scrollable_frame, "THS - True Heading & Status", NMEAGenerator.ths, "HE", ths_fields, icon_path="assets/icon_heading.png"))
        
        # VTG
        vtg_fields = [
            ("course_true", "Course True", "float", 180.0, {"min": 0, "max": 359}),
            ("course_mag", "Course Mag", "float", 180.0, {"min": 0, "max": 359}),
            ("speed_knots", "Speed (knots)", "float", 12.0, {"min": 0, "max": 100}),
            ("speed_kmh", "Speed (km/h)", "float", 22.2, {"min": 0, "max": 185}),
        ]
        self.frame_controls.append(NMEAFrameControl(self.scrollable_frame, "VTG - Course & Speed", NMEAGenerator.vtg, "GP", vtg_fields, icon_path="assets/icon_speed.png"))

        # GLL
        gll_fields = [
            ("lat", "Latitude (DDMM.MM)", "float", 4850.00, {"min": 0, "max": 9000}),
            ("lat_dir", "N/S", "enum", "N", {"values": ["N", "S"]}),
            ("lon", "Longitude (DDMM.MM)", "float", 00230.00, {"min": 0, "max": 18000}),
            ("lon_dir", "E/W", "enum", "E", {"values": ["E", "W"]}),
            ("utc_time", "UTC (hhmmss.ss)", "time", "120000.00", {"auto_update": True}),
        ]
        self.frame_controls.append(NMEAFrameControl(self.scrollable_frame, "GLL - Geo Position", NMEAGenerator.gll, "GP", gll_fields, icon_path="assets/icon_position.png"))

        # ZDA
        zda_fields = [
            ("utc_time", "UTC (hhmmss.ss)", "time", "120000.00", {"auto_update": True}),
            ("day", "Day", "float", 1, {"min": 1, "max": 31}),
            ("month", "Month", "float", 1, {"min": 1, "max": 12}),
            ("year", "Year", "float", 2024, {"min": 2000, "max": 2100}),
        ]
        self.frame_controls.append(NMEAFrameControl(self.scrollable_frame, "ZDA - Date & Time", NMEAGenerator.zda, "GP", zda_fields, icon_path="assets/icon_time.png"))


        # Pack all
        for fc in self.frame_controls:
            fc.pack(fill="x", padx=5, pady=5)

if __name__ == "__main__":
    app = SimulatorApp()
    app.mainloop()
