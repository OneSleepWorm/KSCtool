#!/usr/bin/env python3
"""Send flash data to serial port in batches"""

import os

def main():
    """Main function"""
    # 获取用户输入
    filename = input("请输入flash文件名: ")
    fileaddr = input("请输入文件起始地址: ")
    # 处理十六进制字节数输入
    while True:
        count_input = input("请输入要发送的字节数: ")
        try:
            count = int(count_input, 0)  # 自动检测进制
            break
        except ValueError:
            print("输入格式错误，请输入有效的数字（十进制或十六进制，如0xA4000）")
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
        "serial input flash init"
    ])
    
    # 分段清理 flash 数据（每次清理 0x1000 字节）
    clear_batch_size = 0x1000
    total_clear_count = count
    clear_offset = 0
    
    while total_clear_count > 0:
        current_clear_addr = f"0x{int(flashaddr, 0) + clear_offset:x}" if clear_offset > 0 else flashaddr
        commands.append(f"serial input flash clear {current_clear_addr}")
        clear_offset += clear_batch_size
        total_clear_count -= clear_batch_size
    
    # 添加一次写入命令（下位机已支持大块数据写入）
    commands.append(f"serial input flash write {flashaddr} {count}")
    
    # 搬运数据循环
    addroffest = 0
    remaining_count = count
    batch_size = 256  # 缓冲区大小
    
    while remaining_count > 0:
        # 计算本次发送的字节数
        current_count = batch_size if remaining_count >= batch_size else remaining_count
        
        # 计算当前地址
        current_fileaddr = f"0x{int(fileaddr, 0)+addroffest:x}" if addroffest > 0 else fileaddr
        
        # 添加搬运命令（不再需要每次执行flash write命令）
        commands.extend([
            f"flash read {filenum} {current_fileaddr} {current_count}",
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