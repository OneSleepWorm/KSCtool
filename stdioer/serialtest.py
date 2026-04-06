#!/usr/bin/env python3
"""Serial test script that generates a command file"""

import os

def main():
    """Main function"""
    # 创建 build 目录（如果不存在）
    build_dir = "./build"
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
    
    # 生成命令文件
    command_file = os.path.join(build_dir, "serialtest.txt")
    
    commands = [
        "serial set COM6 115200",
        "serial open",
        "serial input helloserial",
        "serial close"
    ]
    
    with open(command_file, 'w', encoding='utf-8') as f:
        f.write("# Serial test commands\n")
        for command in commands:
            f.write(command + '\n')
    
    print(f"成功生成命令文件: {command_file}")
    print("生成的命令：")
    for command in commands:
        print(f"  - {command}")

if __name__ == "__main__":
    main()
