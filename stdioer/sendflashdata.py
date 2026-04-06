#!/usr/bin/env python3
"""Send flash data to serial port in batches"""

import os

def main():
    """Main function"""
    # 获取用户输入
    filename = input("请输入flash文件名: ")
    fileaddr = input("请输入文件起始地址: ")
    count = int(input("请输入要发送的字节数: "))
    flashaddr = input("请输入flash目标地址: ")
    com_port = input("请输入串口号: ")
    baudrate = input("请输入波特率: ")
    
    # 定义文件序号（暂定值为1）
    filenum = 1
    
    # 创建 build 目录（如果不存在）
    build_dir = "./build"
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
    
    # 生成命令文件
    command_file = os.path.join(build_dir, "sendflashdata.txt")
    
    commands = []
    
    # 系统初始化
    commands.extend([
        f"serial set {com_port} {baudrate}",
        "flash list",
        f"flash set {filename} {filenum}"
    ])
    
    # 下位机初始化
    commands.extend([
        "serial input flash init",
        f"serial input flash clear {flashaddr}"
    ])
    
    # 搬运数据循环
    addroffest = 0
    remaining_count = count
    batch_size = 256  # 缓冲区大小
    
    while remaining_count > 0:
        # 计算本次发送的字节数
        current_count = batch_size if remaining_count >= batch_size else remaining_count
        
        # 计算当前地址
        current_fileaddr = f"0x{int(fileaddr, 0)+addroffest:x}" if addroffest > 0 else fileaddr
        current_flashaddr = f"0x{int(flashaddr, 0)+addroffest:x}" if addroffest > 0 else flashaddr
        
        # 添加搬运命令
        commands.extend([
            f"flash read {filenum} {current_fileaddr} {current_count}",
            f"serial input flash write {current_flashaddr} {current_count}",
            f"serial sendarray {current_count} 1"
        ])
        
        # 更新偏移量和剩余字节数
        addroffest += current_count
        remaining_count -= current_count
    
    # 程序结束
    commands.extend([
        "serial input flash deinit",
        "serial close"
    ])
    
    # 写入命令文件
    with open(command_file, 'w', encoding='utf-8') as f:
        f.write("# Send flash data commands\n")
        for command in commands:
            f.write(command + '\n')
    
    print(f"\n成功生成命令文件: {command_file}")
    print("生成的命令：")
    for command in commands:
        print(f"  - {command}")
    
    print("\n使用方法：")
    print("1. 执行 stdioer buildlist 查看文件序号")
    print("2. 执行 stdioer run <filenum> 运行命令文件")

if __name__ == "__main__":
    main()