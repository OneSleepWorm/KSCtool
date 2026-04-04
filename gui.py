#!/usr/bin/env python3
"""Toolbox GUI module"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import queue
from tool import toolserial

# Global GUI instance for communication from tool.py
toolbox_gui = None

class ToolboxGUI:
    """Toolbox GUI class"""
    
    def __init__(self, root):
        """Initialize the GUI"""
        global toolbox_gui
        toolbox_gui = self
        
        self.root = root
        self.root.title("Toolbox")
        self.root.geometry("800x600")
        
        # Create a queue for thread-safe communication
        self.queue = queue.Queue()
        
        # Create main notebook for tool tabs
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create serial tool tab
        self.serial_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.serial_tab, text="串口工具")
        
        # Setup serial tool UI
        self.setup_serial_ui()
        
        # Start the queue processing thread
        self.queue_thread = threading.Thread(target=self.process_queue, daemon=True)
        self.queue_thread.start()
        
        # Redirect print to log area
        self.original_print = print
        import builtins
        builtins.print = self.gui_print
    
    def setup_serial_ui(self):
        """Setup serial tool UI"""
        # Create main frame
        main_frame = ttk.Frame(self.serial_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Top frame for port selection
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.X, pady=5)
        
        # Port selection
        ttk.Label(top_frame, text="串口：").pack(side=tk.LEFT, padx=5)
        self.port_var = tk.StringVar()
        self.port_combobox = ttk.Combobox(top_frame, textvariable=self.port_var, width=15)
        self.port_combobox.pack(side=tk.LEFT, padx=5)
        
        # Baud rate selection
        ttk.Label(top_frame, text="波特率：").pack(side=tk.LEFT, padx=5)
        self.baud_var = tk.StringVar(value="9600")
        self.baud_combobox = ttk.Combobox(top_frame, textvariable=self.baud_var, values=["9600", "115200"], width=10)
        self.baud_combobox.pack(side=tk.LEFT, padx=5)
        
        # Connect button
        self.connect_button = ttk.Button(top_frame, text="连接", command=self.connect_serial)
        self.connect_button.pack(side=tk.LEFT, padx=5)
        
        # Refresh ports button
        self.refresh_button = ttk.Button(top_frame, text="刷新", command=self.refresh_ports)
        self.refresh_button.pack(side=tk.LEFT, padx=5)
        
        # Middle frame for data sending
        middle_frame = ttk.Frame(main_frame)
        middle_frame.pack(fill=tk.X, pady=5)
        
        # Data input
        ttk.Label(middle_frame, text="发送数据：").pack(side=tk.LEFT, padx=5)
        self.data_var = tk.StringVar()
        self.data_entry = ttk.Entry(middle_frame, textvariable=self.data_var, width=50)
        self.data_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # Send button
        self.send_button = ttk.Button(middle_frame, text="发送", command=self.send_data)
        self.send_button.pack(side=tk.LEFT, padx=5)
        
        # Bottom frame for data display
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Received data display
        ttk.Label(bottom_frame, text="接收数据：").pack(anchor=tk.W, padx=5)
        self.received_text = scrolledtext.ScrolledText(bottom_frame, height=10, wrap=tk.WORD)
        self.received_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
        self.received_text.config(state=tk.DISABLED)
        
        # Log display
        ttk.Label(bottom_frame, text="日志：").pack(anchor=tk.W, padx=5)
        self.log_text = scrolledtext.ScrolledText(bottom_frame, height=10, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
        self.log_text.config(state=tk.DISABLED)
        
        # Initialize port list
        self.refresh_ports()
    
    def refresh_ports(self):
        """Refresh serial port list"""
        try:
            result = toolserial.topen()
            lines = result.split('\n')
            ports = []
            for line in lines:
                if ',' in line and not line.startswith('toolserial') and not line.startswith('扫描') and not line.startswith('可用波特率'):
                    parts = line.split(',', 1)
                    if len(parts) > 1:
                        ports.append(parts[1].strip())
            
            self.port_combobox['values'] = ports
            if ports:
                self.port_var.set(ports[0])
            
            self.gui_print(result)
        except Exception as e:
            self.gui_print(f"错误：{str(e)}")
    
    def connect_serial(self):
        """Connect to serial port"""
        port = self.port_var.get()
        baud = self.baud_var.get()
        
        if not port:
            self.gui_print("错误：请选择串口")
            return
        
        command = f"{port} {baud}"
        result = toolserial.tcommand(command)
        self.gui_print(result)
    
    def send_data(self):
        """Send data to serial port"""
        data = self.data_var.get()
        if not data:
            self.gui_print("错误：请输入发送数据")
            return
        
        result = toolserial.tinput(data)
        self.gui_print(result)
    
    def gui_print(self, message):
        """Print message to GUI log"""
        self.queue.put(("log", message))
    
    def process_queue(self):
        """Process queue items"""
        while True:
            try:
                item = self.queue.get(block=True)
                if item[0] == "log":
                    self.root.after(0, self.update_log, item[1])
                elif item[0] == "received":
                    self.root.after(0, self.update_received, item[1])
                self.queue.task_done()
            except Exception:
                pass
    
    def update_log(self, message):
        """Update log display"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def update_received(self, message):
        """Update received data display"""
        self.received_text.config(state=tk.NORMAL)
        self.received_text.insert(tk.END, message + "\n")
        self.received_text.see(tk.END)
        self.received_text.config(state=tk.DISABLED)
    
    def close(self):
        """Close the GUI"""
        # Restore original print
        import builtins
        builtins.print = self.original_print
        
        # Close serial tool
        toolserial.tclose()
        
        # Destroy the window
        self.root.destroy()

def main():
    """Main function for GUI"""
    root = tk.Tk()
    gui = ToolboxGUI(root)
    
    # Handle window close
    root.protocol("WM_DELETE_WINDOW", gui.close)
    
    # Run the main loop
    root.mainloop()

if __name__ == "__main__":
    main()
