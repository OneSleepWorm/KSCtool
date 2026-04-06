# generate_flash_commands.py
import os

def main():
    # 获取当前py文件的文件名（不含扩展名）
    current_file = __file__  # 当前文件的完整路径
    filename_without_ext = os.path.splitext(os.path.basename(current_file))[0]
    
    # 获取用户输入
    addr = input("请输入地址 (例如: 0x1000 或 1000): ")
    count = input("请输入数量 (例如: 10): ")
    
    # 处理地址格式
    if addr.startswith('0x') or addr.startswith('0X'):
        addr_int = int(addr, 16)
        addr_str = addr
    else:
        addr_int = int(addr)
        addr_str = addr
    
    # 转换count为整数
    count_int = int(count)
    
    # 创建build目录（如果不存在）
    build_dir = "build"
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
        print(f"已创建目录: {build_dir}")
    
    # 生成文件名：使用py文件自身的名字
    filename = f"{filename_without_ext}.txt"
    filepath = os.path.join(build_dir, filename)
    
    # 写入文件
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f'flash read {addr_str} {count_int}\n')
    
    # 提示完成
    print(f"\n文件已生成: {filepath}")
    print(f"文件名使用了脚本名: {filename_without_ext}.txt")
    
    # 显示文件内容
    print("\n文件内容:")
    print("-" * 40)
    with open(filepath, 'r', encoding='utf-8') as f:
        print(f.read(), end='')
    print("-" * 40)

if __name__ == "__main__":
    main()