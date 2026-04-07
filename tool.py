#!/usr/bin/env python3
"""Toolbox main module"""

import sys
import time
import threading
import serial.tools.list_ports


class CommandNode:
    """Command tree node class"""
    
    def __init__(self, name):
        """Initialize a command node"""
        self.name = name
        self.children = {}
        self.function = None
        self.params = []
        self.brief = ""
    
    def add_child(self, child_node):
        """Add a child node"""
        self.children[child_node.name] = child_node
        return child_node
    
    def set_function(self, func, params, brief):
        """Set function for leaf node"""
        self.function = func
        self.params = params
        self.brief = brief
    
    def find_node(self, command_parts):
        """Find node by command parts"""
        if not command_parts:
            return self
        
        first_part = command_parts[0]
        if first_part in self.children:
            return self.children[first_part].find_node(command_parts[1:])
        return None
    
    def execute_command(self, command_str):
        """Execute command from string"""
        parts = command_str.strip().split()
        if not parts:
            return "错误：命令不能为空"
        
        # Find the node by traversing parts
        current_node = self
        path_parts = []
        
        for part in parts:
            if part in current_node.children:
                path_parts.append(part)
                current_node = current_node.children[part]
            else:
                break
        
        # Check if we found a node
        if not path_parts:
            return f"错误：未知命令 '{command_str}'"
        
        # Check if it's a leaf node with function
        if not current_node.function:
            return f"错误：命令 '{command_str}' 不完整"
        
        # Calculate remaining parts for parameters
        remaining_parts = parts[len(path_parts):]
        param_count = len(current_node.params)
        
        # Check parameter count (allow optional parameters)
        if len(remaining_parts) < param_count:
            # For methods with optional parameters, we'll let Python handle the default values
            pass
        
        # Convert parameters
        try:
            params = []
            for i, (param_name, param_type) in enumerate(current_node.params):
                # Check if we have enough parts
                if i >= len(remaining_parts):
                    # Not enough parts, let Python handle default values
                    break
                
                if param_type == str:
                    # For string parameters, join all remaining parts
                    if i == len(current_node.params) - 1:
                        param_value = " ".join(remaining_parts[i:])
                    else:
                        param_value = remaining_parts[i]
                else:
                    # Handle hexadecimal numbers
                    param_str = remaining_parts[i]
                    if param_str.startswith('0x') or param_str.startswith('0X'):
                        param_value = int(param_str, 16)
                    else:
                        param_value = param_type(param_str)
                params.append(param_value)
        except ValueError as e:
            return f"错误：参数类型错误：{str(e)}"
        
        # Execute the function
        try:
            result = current_node.function(*params)
            return result
        except Exception as e:
            return f"错误：执行命令失败：{str(e)}"










class SerialTool:
    """Serial communication tool"""
    
    def __init__(self):
        """Initialize the serial tool"""
        self.serial_port = None
        self.waittime = 3  # Wait time in seconds
        self.listening_thread = None
        self.is_listening = False
        self.com = "COM6"  # Default COM port
        self.baudrate = 115200  # Default baud rate
        # 自己的缓冲区
        self.ownbuffer = bytearray(256)
        # 引用别人的缓冲区
        self.otherbuffer = None
        # 回调函数
        self.sendcallback = self.default_send_callback
        self.receivecallback = self.default_receive_callback
        # 完成标志位，初始为1，避免首次发送被阻塞
        self.completion_flag = 1
        # 超时回调
        self.timeout_callback = self.default_timeout_callback
    
    def set(self, com, baudrate):
        """Set serial port parameters and connect"""
        # Validate baud rate
        try:
            baudrate = int(baudrate)
            if baudrate not in [9600, 115200]:
                return "警告：波特率必须是9600或115200"
        except ValueError:
            return "警告：波特率必须是整数"
        
        # Validate port name
        ports = [port.device for port in serial.tools.list_ports.comports()]
        # For testing purposes, allow any COM port
        if com.upper() not in [p.upper() for p in ports] and not com.upper().startswith("COM"):
            return f"警告：串口 {com} 不可用"
        
        # Update properties
        self.com = com
        self.baudrate = baudrate
        
        # Close existing port if open
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        
        # Open new port
        try:
            self.serial_port = serial.Serial(com, baudrate, timeout=0.1)
            
            # Start listening thread
            self.is_listening = True
            self.listening_thread = threading.Thread(target=self._listen_serial, daemon=True)
            self.listening_thread.start()
            
            return f"成功连接到 {com}，波特率：{baudrate}\n开始持续监听串口数据..."
        except Exception as e:
            return f"警告：无法连接到串口 {com}：{str(e)}"
    
    def open(self):
        """Open serial port with existing properties"""
        # Close existing port if open
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        
        # Open port
        try:
            self.serial_port = serial.Serial(self.com, self.baudrate, timeout=0.1)
            
            # Start listening thread
            self.is_listening = True
            self.listening_thread = threading.Thread(target=self._listen_serial, daemon=True)
            self.listening_thread.start()
            self.completion_flag = 1
            return f"成功连接到 {self.com}，波特率：{self.baudrate}\n开始持续监听串口数据..."
        except Exception as e:
            return f"警告：无法连接到串口 {self.com}：{str(e)}"
    
    def input(self, data):
        """Send data to serial port"""
        if not self.serial_port or not self.serial_port.is_open:
            return "警告：串口未连接"
        
        try:
            # 阻塞检查标志位是否非0
            import time
            start_time = time.time()
            timeout = 10  # 10秒超时
            while self.completion_flag == 0 and (time.time() - start_time) < timeout:
                time.sleep(0.1)
            
            if self.completion_flag == 0:
                # 超时，调用超时回调
                timeout_result = self.timeout_callback()
                return f"超时：{timeout_result}"
            
            # 清零标志位
            self.completion_flag = 0
            # Send data to serial port
            self.serial_port.write(data.encode())
            # 调用回调函数
            return f"已发送数据：{data}"
        except Exception as e:
            return f"警告：发送数据失败：{str(e)}"
    
    def close(self):
        """Close the serial port"""
        # Stop listening thread
        self.is_listening = False
        if self.listening_thread:
            self.listening_thread.join(timeout=1)
        
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            return "Serial port closed"
        return "Serial port already closed"
    
    def default_send_callback(self, data):
        """Default send callback function"""
        # 打印发送的数据
        hex_data = ' '.join(f'{b:02x}' for b in data)
        try:
            str_data = data.decode('utf-8', errors='replace')
        except:
            str_data = "无法解析为字符串"
        
        result = f"发送成功：\n"
        result += f"十六进制: {hex_data}\n"
        result += f"字符串: {str_data}\n"
        result += f"发送了 {len(data)} 字节"
        return result
    
    def default_receive_callback(self, data):
        """Default receive callback function"""
        # 打印接收的数据
        hex_data = ' '.join(f'{b:02x}' for b in data)
        try:
            str_data = data.decode('utf-8', errors='replace')
        except:
            str_data = "无法解析为字符串"
        
        result = f"<serial>接收到数据：\n"
        result += f"十六进制: {hex_data}\n"
        result += f"字符串: {str_data}\n"
        result += f"接收到了 {len(data)} 字节"
        
        # 清零缓冲区并写入数据
        self.ownbuffer = bytearray(256)
        self.ownbuffer[:len(data)] = data
        
        # 检查最后一位是否为0x00
        if data and data[-1] == 0x00:
            self.completion_flag = 1
            result += "\n检测到完成信号，设置标志位"
        
        return result
    
    def default_timeout_callback(self):
        """Default timeout callback function"""
        return "等待超时"
    
    def sendarray(self, count, citer=1):
        """Send count bytes to serial port"""
        if not self.serial_port or not self.serial_port.is_open:
            return "警告：串口未连接"
        
        # 根据citer选择缓冲区
        if citer == 0:
            buffer = self.ownbuffer
        else:
            if not self.otherbuffer:
                return "警告：otherbuffer未初始化"
            buffer = self.otherbuffer
        
        try:
            # 阻塞检查标志位是否非0
            import time
            start_time = time.time()
            timeout = 10  # 10秒超时
            while self.completion_flag == 0 and (time.time() - start_time) < timeout:
                time.sleep(0.1)
            
            if self.completion_flag == 0:
                # 超时，调用超时回调
                timeout_result = self.timeout_callback()
                return f"超时：{timeout_result}"
            
            # 清零标志位
            self.completion_flag = 0
            # 发送缓冲区中的前count个字节
            data = buffer[:count]
            self.serial_port.write(data)
            # 调用回调函数
            return self.sendcallback(data)
        except Exception as e:
            return f"警告：发送数据失败：{str(e)}"
    
    def _listen_serial(self):
        """Listen for serial data in a separate thread"""
        while self.is_listening and self.serial_port and self.serial_port.is_open:
            try:
                if self.serial_port.in_waiting > 0:
                    data = self.serial_port.read(self.serial_port.in_waiting)
                    try:
                        # 调用接收回调函数
                        result = self.receivecallback(data)
                        print(result)
                        # Try to send to GUI if available
                        try:
                            from gui import toolbox_gui
                            if toolbox_gui:
                                try:
                                    received_data = data.decode('utf-8', errors='replace')
                                    toolbox_gui.queue.put(("received", received_data))
                                except:
                                    pass
                        except ImportError:
                            pass
                    except Exception as e:
                        print(f"<serial>处理接收数据错误：{str(e)}")
                time.sleep(0.1)
            except Exception as e:
                if self.is_listening:
                    print(f"<serial>监听错误：{str(e)}")
                break


# Create the tool instances
serial_tool = SerialTool()

class SystemTool:
    """System management tool"""
    
    def close(self):
        """Close the program"""
        import sys
        sys.exit()
        return "Closing program..."

system_tool = SystemTool()

class FlashTool:
    """Flash simulation tool"""
    
    def __init__(self):
        """Initialize the flash tool"""
        self.data_dir = "./data"
        # 创建data目录（如果不存在）
        import os
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        # 自己的缓冲区
        self.ownbuffer = bytearray(256)
        # 引用别人的缓冲区
        self.otherbuffer = None
        # 文件序号映射（上限10个）
        self.file_map = {}
        # 回调函数
        self.readcallback = self.default_read_callback
        self.writecallback = self.default_write_callback
    
    def default_read_callback(self, data):
        """Default read callback function"""
        # 打印十六进制和字符串形式的数据
        hex_data = ' '.join(f'{b:02x}' for b in data)
        try:
            str_data = data.decode('utf-8', errors='replace')
        except:
            str_data = "无法解析为字符串"
        
        result = f"读取成功：\n"
        result += f"十六进制: {hex_data}\n"
        result += f"字符串: {str_data}\n"
        result += f"读取了 {len(data)} 字节"
        return result
    
    def default_write_callback(self, count):
        """Default write callback function"""
        return f"成功写入 {count} 字节到文件"
    
    def list(self):
        """List bin files in data directory"""
        import os
        # 清空文件映射
        self.file_map.clear()
        # 获取data目录下的bin文件
        bin_files = [f for f in os.listdir(self.data_dir) if f.endswith('.bin')]
        # 限制最多10个文件
        bin_files = bin_files[:10]
        
        if not bin_files:
            return "data目录下没有bin文件"
        
        result = "data目录下的bin文件：\n"
        for i, file_name in enumerate(bin_files, 1):
            file_path = os.path.join(self.data_dir, file_name)
            self.file_map[i] = file_path
            file_size = os.path.getsize(file_path)
            result += f"[{i}] {file_name} (大小: {file_size} 字节)\n"
        
        return result
    
    def read(self, file_num, addr, count):
        """Read data from bin file"""
        # 检查文件序号是否存在
        if file_num not in self.file_map:
            return f"错误：文件序号 {file_num} 不存在，请先执行 flash list"
        
        file_path = self.file_map[file_num]
        
        try:
            with open(file_path, 'rb') as f:
                # 移动到指定地址
                f.seek(addr)
                # 读取数据
                data = f.read(count)
                
                if not data:
                    return "错误：读取数据失败，可能超出文件范围"
                
                # 存储到缓冲区
                self.ownbuffer[:len(data)] = data
                # 填充剩余部分为0
                self.ownbuffer[len(data):] = b'\x00'
                
                # 调用回调函数
                return self.readcallback(data)
        except Exception as e:
            return f"错误：读取文件失败：{str(e)}"
    
    def write(self, file_num, addr, count, citer=0):
        """Write data to bin file"""
        # 检查文件序号是否存在
        if file_num not in self.file_map:
            return f"错误：文件序号 {file_num} 不存在，请先执行 flash list"
        
        file_path = self.file_map[file_num]
        
        try:
            # 读取文件内容
            with open(file_path, 'rb') as f:
                content = bytearray(f.read())
            
            # 确保文件大小足够
            if len(content) < addr + count:
                # 扩展文件
                content.extend(b'\x00' * (addr + count - len(content)))
            
            # 根据citer选择缓冲区
            if citer == 0:
                buffer = self.ownbuffer
            else:
                if not self.otherbuffer:
                    return "错误：otherbuffer未初始化"
                buffer = self.otherbuffer
            
            # 从缓冲区读取数据并写入
            content[addr:addr+count] = buffer[:count]
            
            # 写回文件
            with open(file_path, 'wb') as f:
                f.write(content)
            
            # 调用回调函数
            return self.writecallback(count)
        except Exception as e:
            return f"错误：写入文件失败：{str(e)}"
    
    def set(self, filename, filenum):
        """Set file path to specified file number"""
        import os
        
        # 检查文件序号是否在有效范围内
        if filenum < 1 or filenum > 10:
            return "错误：文件序号必须在1-10之间"
        
        # 遍历所有文件，查找匹配的文件名
        found = False
        for file_path in self.file_map.values():
            if os.path.basename(file_path) == filename:
                # 绑定到指定的文件序号
                self.file_map[filenum] = file_path
                found = True
                break
        
        if not found:
            # 尝试在data目录中查找
            data_file = os.path.join(self.data_dir, filename)
            if os.path.exists(data_file):
                self.file_map[filenum] = data_file
                found = True
        
        if found:
            return f"成功将文件 {filename} 绑定到序号 {filenum}"
        else:
            return f"错误：未找到文件 {filename}"



flash_tool = FlashTool()

class StdioerTool:
    """Stdioer tool for executing commands from text files"""
    
    def __init__(self):
        """Initialize the stdioer tool"""
        import os
        self.stdioer_dir = "./stdioer"
        self.build_dir = "./build"
        # 创建stdioer和build目录（如果不存在）
        if not os.path.exists(self.stdioer_dir):
            os.makedirs(self.stdioer_dir)
        if not os.path.exists(self.build_dir):
            os.makedirs(self.build_dir)
        # 文件序号映射（上限10个）
        self.file_map = {}
    
    def pylist(self):
        """List py files in stdioer directory"""
        import os
        # 清空文件映射
        self.file_map.clear()
        # 获取stdioer目录下的py文件
        py_files = [f for f in os.listdir(self.stdioer_dir) if f.endswith('.py')]
        # 限制最多10个文件
        py_files = py_files[:10]
        
        if not py_files:
            return "stdioer目录下没有py文件"
        
        result = "stdioer目录下的py文件：\n"
        for i, file_name in enumerate(py_files, 1):
            file_path = os.path.join(self.stdioer_dir, file_name)
            self.file_map[i] = file_path
            file_size = os.path.getsize(file_path)
            result += f"[{i}] {file_name} (大小: {file_size} 字节)\n"
        
        return result
    
    def buildlist(self):
        """List txt files in build directory"""
        import os
        # 清空文件映射
        self.file_map.clear()
        # 获取build目录下的txt文件
        txt_files = [f for f in os.listdir(self.build_dir) if f.endswith('.txt')]
        # 限制最多10个文件
        txt_files = txt_files[:10]
        
        if not txt_files:
            return "build目录下没有txt文件"
        
        result = "build目录下的txt文件：\n"
        for i, file_name in enumerate(txt_files, 1):
            file_path = os.path.join(self.build_dir, file_name)
            self.file_map[i] = file_path
            file_size = os.path.getsize(file_path)
            result += f"[{i}] {file_name} (大小: {file_size} 字节)\n"
        
        return result
    
    def run(self, filenum):
        """Run file by file number"""
        import os
        import subprocess
        
        if filenum not in self.file_map:
            return f"错误：文件序号 {filenum} 不存在，请先执行 stdioer pylist 或 stdioer buildlist"
        
        file_path = self.file_map[filenum]
        
        try:
            if file_path.endswith('.txt'):
                log_dir = "./log"
                if not os.path.exists(log_dir):
                    os.makedirs(log_dir)
                timestamp = time.strftime('%Y%m%d_%H%M%S')
                log_filename = f"{os.path.splitext(os.path.basename(file_path))[0]}_{timestamp}.log"
                log_file_path = os.path.join(log_dir, log_filename)
                log_content = []
                
                total_commands = 0
                executed_commands = 0
                total_start_time = time.time()
                
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith('#'):
                            continue
                        total_commands += 1
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        for i, line in enumerate(f, 1):
                            line = line.strip()
                            if not line or line.startswith('#'):
                                continue
                            
                            if total_commands > 0:
                                progress = (executed_commands + 1) / total_commands * 100
                                progress_str = f"进度: {progress:.1f}% ({executed_commands + 1}/{total_commands})"
                                print(progress_str)
                                log_content.append(progress_str)
                            
                            start_time = time.time()
                            cmd_result = root_node.execute_command(line)
                            execution_time = time.time() - start_time
                            
                            print_str = f"执行命令: {line} | 时间: {execution_time:.4f}s"
                            print(print_str)
                            log_content.append(print_str)
                            
                            if cmd_result:
                                result_str = f"  结果: {cmd_result}"
                                print(result_str)
                                log_content.append(result_str)
                            
                            executed_commands += 1
                except KeyboardInterrupt:
                    total_time = time.time() - total_start_time
                    print(f"\n用户中断执行! 已执行: {executed_commands}, 剩余: {total_commands - executed_commands}, 总时间: {total_time:.4f}s")
                
                total_time = time.time() - total_start_time
                finish_str = f"执行完成! 总命令数: {executed_commands} | 总时间: {total_time:.4f}s | 完成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}"
                print(finish_str)
                log_content.append(finish_str)
                
                with open(log_file_path, 'w', encoding='utf-8') as log_file:
                    log_file.write('\n'.join(log_content))
                
                return f"执行完成，成功执行 {executed_commands} 条命令，总时间 {total_time:.4f}s，日志: {log_file_path}"
            elif file_path.endswith('.py'):
                # 运行py文件
                result = f"开始运行py文件: {file_path}\n"
                
                # 运行py文件
                py_result = subprocess.run(["python", file_path], capture_output=True, text=True)
                result += f"py文件输出: {py_result.stdout}\n"
                if py_result.stderr:
                    result += f"py文件错误: {py_result.stderr}\n"
                
                # 检查是否有同名txt文件
                py_filename = os.path.basename(file_path)
                txt_filename = os.path.splitext(py_filename)[0] + '.txt'
                txt_file_path = os.path.join(self.build_dir, txt_filename)
                
                if os.path.exists(txt_file_path):
                    result += f"发现同名txt文件: {txt_file_path}\n"
                    # 更新文件映射
                    self.file_map[filenum] = txt_file_path
                    result += f"已更新文件序号 {filenum} 为: {txt_file_path}\n"
                    # 自动运行txt文件
                    result += ""
                    with open(txt_file_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    
                    for line in lines:
                        line = line.strip()
                        if not line or line.startswith('#'):
                            continue
                        
                        # 执行命令
                        cmd_result = root_node.execute_command(line)
                        if cmd_result:
                            result += f"{cmd_result}\n"
                else:
                    result += "未发现同名txt文件，执行结束\n"
                
                return result
            else:
                return "错误：不支持的文件类型，仅支持 .py 和 .txt 文件"
        except Exception as e:
            return f"错误：运行文件失败：{str(e)}"
    
    def set(self, filename, filenum):
        """Set file path to specified file number"""
        import os
        
        # 检查文件序号是否在有效范围内
        if filenum < 1 or filenum > 10:
            return "错误：文件序号必须在1-10之间"
        
        # 遍历所有文件，查找匹配的文件名
        found = False
        for file_path in self.file_map.values():
            if os.path.basename(file_path) == filename:
                # 绑定到指定的文件序号
                self.file_map[filenum] = file_path
                found = True
                break
        
        if not found:
            # 尝试在stdioer目录和build目录中查找
            stdioer_file = os.path.join(self.stdioer_dir, filename)
            build_file = os.path.join(self.build_dir, filename)
            
            if os.path.exists(stdioer_file):
                self.file_map[filenum] = stdioer_file
                found = True
            elif os.path.exists(build_file):
                self.file_map[filenum] = build_file
                found = True
        
        if found:
            return f"成功将文件 {filename} 绑定到序号 {filenum}"
        else:
            return f"错误：未找到文件 {filename}"



stdioer_tool = StdioerTool()

# 建立缓冲区引用关系
serial_tool.otherbuffer = flash_tool.ownbuffer
flash_tool.otherbuffer = serial_tool.ownbuffer

# Create command tree
root_node = CommandNode("root")

# Add serial node and its children
serial_node = root_node.add_child(CommandNode("serial"))
serial_set_node = serial_node.add_child(CommandNode("set"))
serial_set_node.set_function(serial_tool.set, [("com", str), ("baudrate", int)], "设置串口参数并连接")
serial_open_node = serial_node.add_child(CommandNode("open"))
serial_open_node.set_function(serial_tool.open, [], "打开串口")
serial_input_node = serial_node.add_child(CommandNode("input"))
serial_input_node.set_function(serial_tool.input, [("data", str)], "发送数据到串口")
serial_sendarray_node = serial_node.add_child(CommandNode("sendarray"))
serial_sendarray_node.set_function(serial_tool.sendarray, [("count", int), ("citer", int)], "向已连接的串口发送count个字节")
serial_close_node = serial_node.add_child(CommandNode("close"))
serial_close_node.set_function(serial_tool.close, [], "关闭串口")

# Add system node and its children
system_node = root_node.add_child(CommandNode("system"))
system_close_node = system_node.add_child(CommandNode("close"))
system_close_node.set_function(system_tool.close, [], "关闭程序")

# Add flash node and its children
flash_node = root_node.add_child(CommandNode("flash"))
flash_list_node = flash_node.add_child(CommandNode("list"))
flash_list_node.set_function(flash_tool.list, [], "列出data目录下的bin文件")
flash_read_node = flash_node.add_child(CommandNode("read"))
flash_read_node.set_function(flash_tool.read, [("file_num", int), ("addr", int), ("count", int)], "读取指定序号文件的数据")
flash_write_node = flash_node.add_child(CommandNode("write"))
flash_write_node.set_function(flash_tool.write, [("file_num", int), ("addr", int), ("count", int), ("citer", int)], "向指定序号文件写入数据")
flash_set_node = flash_node.add_child(CommandNode("set"))
flash_set_node.set_function(flash_tool.set, [("filename", str), ("filenum", int)], "将文件绑定到指定序号")

# Add stdioer node and its children
stdioer_node = root_node.add_child(CommandNode("stdioer"))
stdioer_pylist_node = stdioer_node.add_child(CommandNode("pylist"))
stdioer_pylist_node.set_function(stdioer_tool.pylist, [], "列出stdioer目录下的py文件")
stdioer_buildlist_node = stdioer_node.add_child(CommandNode("buildlist"))
stdioer_buildlist_node.set_function(stdioer_tool.buildlist, [], "列出build目录下的txt文件")
stdioer_run_node = stdioer_node.add_child(CommandNode("run"))
stdioer_run_node.set_function(stdioer_tool.run, [("filenum", int)], "运行指定序号的文件")
stdioer_set_node = stdioer_node.add_child(CommandNode("set"))
stdioer_set_node.set_function(stdioer_tool.set, [("filename", str), ("filenum", int)], "将文件绑定到指定序号")


def command():
    """Main interface function"""
    try:
        user_input = input(">>> ")
        result = root_node.execute_command(user_input)
        print(result)
    except EOFError:
        # Handle end of input (e.g., when piped input ends)
        print("\nExiting...")
        serial_tool.close()
        sys.exit()


def main():
    """Main function"""
    print("Toolbox initialized")
    print("可用命令:")
    print("serial set <com> <baudrate> - 设置串口参数并连接")
    print("serial open - 打开串口")
    print("serial input <data> - 发送数据到串口")
    print("serial sendarray <count> [citer] - 向已连接的串口发送count个字节，citer=0使用ownbuffer，citer=1使用otherbuffer（默认1）")
    print("serial close - 关闭串口")
    print("flash list - 列出data目录下的bin文件")
    print("flash read <file_num> <addr> <count> - 读取指定序号文件的数据")
    print("flash write <file_num> <addr> <count> [citer] - 向指定序号文件写入数据，citer=0使用ownbuffer，citer=1使用otherbuffer（默认0）")
    print("flash set <filename> <filenum> - 将文件绑定到指定序号")
    print("stdioer pylist - 列出stdioer目录下的py文件")
    print("stdioer buildlist - 列出build目录下的txt文件")
    print("stdioer run <filenum> - 运行指定序号的文件")
    print("stdioer set <filename> <filenum> - 将文件绑定到指定序号")
    print("system close - 关闭程序")
    
    # Main command loop
    while True:
        try:
            command()
        except KeyboardInterrupt:
            print("\nExiting...")
            # Close serial port
            serial_tool.close()
            sys.exit()


if __name__ == "__main__":
    main()
