#!/usr/bin/env python3
"""Toolbox main module"""

import sys
import time
import threading
import serial.tools.list_ports




class Tool:
    """Tool class - core of the project"""
    
    def __init__(self, name="tool"):
        """Initialize the tool"""
        self.name = name
        self.is_open = False
        self.tool = None
    
    def topen(self):
        """Start the tool"""
        self.is_open = True
        return f"{self.name} opened"
    
    def tcommand(self, command):
        """Execute a command"""
        if not self.is_open:
            return f"{self.name} is not open"
        return f"Executing command: {command}"
    
    def tinput(self, prompt):
        """Custom input function"""
        if not self.is_open:
            return f"{self.name} is not open"
        return input(prompt)
    
    def tclose(self):
        """Close the tool"""
        self.is_open = False
        return f"{self.name} closed"


class ToolSystem(Tool):
    """ToolSystem class - system management tool"""
    
    def __init__(self):
        """Initialize the tool system"""
        super().__init__(name="toolsystem")
    
    def topen(self):
        """Open system tool"""
        self.is_open = True
        return f"{self.name} opened"
    
    def tcommand(self, command):
        """Execute a command"""
        if not self.is_open:
            return f"{self.name} is not open"
        return ""
    
    def tinput(self, prompt):
        """Custom input function"""
        if not self.is_open:
            return f"{self.name} is not open"
        return ""
    
    def tclose(self):
        """Close the program"""
        self.is_open = False
        import sys
        sys.exit()
        return "Closing program..."





class ToolSerial(Tool):
    """ToolSerial class - serial communication tool"""
    
    def __init__(self):
        """Initialize the serial tool"""
        super().__init__(name="toolserial")
        self.serial_port = None
        self.waittime = 3  # Wait time in seconds
        self.listening_thread = None
        self.is_listening = False
    
    def topen(self):
        """Start the serial tool"""
        self.is_open = True
        result = [f"{self.name} opened", "扫描出可用串口：", "0,重新扫描"]
        # Scan and collect available serial ports
        ports = serial.tools.list_ports.comports()
        for i, port in enumerate(ports, 1):
            result.append(f"{i},{port.device}")
        # Inform about available baud rates
        result.append("可用波特率：9600, 115200")
        return "\n".join(result)
    
    def tcommand(self, command):
        """Execute a command for serial communication"""
        if not self.is_open:
            return f"{self.name} is not open"
        
        # Split command into parts
        parts = command.split()
        
        # Handle rescan request
        if parts and parts[0] == "0":
            return self.topen()
        
        # Validate command format
        if len(parts) != 2:
            return "警告：命令格式错误，需要两个参数：串口名称 和 波特率"
        
        port_name, baud_rate_str = parts
        
        # Validate baud rate
        try:
            baud_rate = int(baud_rate_str)
            if baud_rate not in [9600, 115200]:
                return "警告：波特率必须是9600或115200"
        except ValueError:
            return "警告：波特率必须是整数"
        
        # Validate port name
        ports = [port.device for port in serial.tools.list_ports.comports()]
        # For testing purposes, allow any COM port
        if port_name.upper() not in [p.upper() for p in ports] and not port_name.upper().startswith("COM"):
            return f"警告：串口 {port_name} 不可用"
        
        # Close existing port if open
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        
        # Open new port
        try:
            self.serial_port = serial.Serial(port_name, baud_rate, timeout=0.1)
            
            # Start listening thread
            self.is_listening = True
            self.listening_thread = threading.Thread(target=self._listen_serial, daemon=True)
            self.listening_thread.start()
            
            return f"成功连接到 {port_name}，波特率：{baud_rate}\n开始持续监听串口数据..."
        except Exception as e:
            return f"警告：无法连接到串口 {port_name}：{str(e)}"
    
    def tinput(self, data):
        """Send data to serial port"""
        if not self.is_open:
            return f"{self.name} is not open"
        
        if not self.serial_port or not self.serial_port.is_open:
            return "警告：串口未连接"
        
        try:
            # Send data to serial port
            self.serial_port.write(data.encode())
            return f"已发送数据：{data}"
        except Exception as e:
            return f"警告：发送数据失败：{str(e)}"
    
    def _listen_serial(self):
        """Listen for serial data in a separate thread"""
        while self.is_listening and self.serial_port and self.serial_port.is_open:
            try:
                if self.serial_port.in_waiting > 0:
                    data = self.serial_port.read(self.serial_port.in_waiting)
                    try:
                        received_data = f"{data.decode('utf-8')}"
                        print(f"<serial>接收到数据：{received_data}")
                        # Try to send to GUI if available
                        try:
                            from gui import toolbox_gui
                            if toolbox_gui:
                                toolbox_gui.queue.put(("received", received_data))
                        except ImportError:
                            pass
                    except UnicodeDecodeError:
                        print(f"<serial>接收到数据（无法解码）：{data}")
                time.sleep(0.1)
            except Exception as e:
                if self.is_listening:
                    print(f"<serial>监听错误：{str(e)}")
                break
    
    def tclose(self):
        """Close the serial tool"""
        # Stop listening thread
        self.is_listening = False
        if self.listening_thread:
            self.listening_thread.join(timeout=1)
        
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            return "Serial port closed\n" + f"{self.name} closed"
        self.is_open = False
        return f"{self.name} closed"


# Create the tool instances
toolserial = ToolSerial()
toolsystem = ToolSystem()


def command():
    """Main interface function"""
    user_input = input(">>> ")
    # Split input into parts
    parts = user_input.split(" ")
    
    if not parts:
        print("无效指令")
        return
    
    # First part is the tool identifier
    tool_identifier = parts[0]
    
    # Determine which tool to use
    tool = None
    if tool_identifier == "/serial":
        tool = toolserial
    elif tool_identifier == "/system":
        tool = toolsystem
    # Add other tools here as needed
    # elif tool_identifier == "/othertool":
    #     tool = othertool_instance
    
    if not tool:
        print(f"未知工具: {tool_identifier}")
        return
    
    # Determine action based on second part
    if len(parts) < 2:
        # No second parameter, use topen
        result = tool.topen()
        print(result)
    else:
        action = parts[1]
        if action == "/open":
            # Use topen
            result = tool.topen()
            print(result)
        elif action == "/command":
            # Pass remaining parameters to tcommand
            command_args = " ".join(parts[2:]) if len(parts) > 2 else ""
            result = tool.tcommand(command_args)
            print(result)
        elif action == "/input" or action == "/i":
            # Pass remaining parameters to tinput
            input_data = " ".join(parts[2:]) if len(parts) > 2 else ""
            result = tool.tinput(input_data)
            print(result)
        elif action == "/close" or action == "/q":
            # Use tclose
            result = tool.tclose()
            print(result)
        else:
            # Treat as command and pass all remaining parameters to tcommand
            command_args = " ".join(parts[1:])
            result = tool.tcommand(command_args)
            print(result)


def main():
    """Main function"""
    print("Toolbox initialized")
    print("可用工具:")
    print("/serial - 串口工具")
    print("/system - 系统管理工具")
    print("使用方式:")
    print("/serial - 打开串口工具")
    print("/serial /open - 打开串口工具")
    print("/serial /command [命令] - 执行串口命令")
    print("/serial /input [数据] - 发送数据到串口")
    print("/serial /close - 关闭串口工具")
    print("/system - 重启程序")
    print("/system /close - 关闭程序")
    
    # Main command loop
    while True:
        try:
            command()
        except KeyboardInterrupt:
            print("\nExiting...")
            # Close all tools
            toolserial.tclose()
            # Add other tools here as needed
            # othertool_instance.tclose()
            sys.exit()


if __name__ == "__main__":
    main()
