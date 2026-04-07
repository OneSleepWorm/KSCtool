# SerialBinProject Tool

命令行工具箱，提供串口通信、Flash文件操作、批量命令执行等功能。

## 功能特性

- **串口通信**：支持串口连接、数据收发、回调函数
- **Flash操作**：二进制文件读写，支持缓冲区管理
- **批量执行**：从文件读取命令并批量执行，支持进度显示和日志记录
- **缓冲区管理**：ownbuffer/otherbuffer 双缓冲区设计，支持数据共享

## 工具列表

| 工具 | 命令前缀 | 功能 |
|------|----------|------|
| SerialTool | `serial` | 串口通信管理 |
| FlashTool | `flash` | 二进制文件读写 |
| StdioerTool | `stdioer` | 批量命令执行 |
| SystemTool | `system` | 系统控制 |

---

## SerialTool 串口通信工具

### 命令列表

| 命令 | 参数 | 说明 |
|------|------|------|
| `serial set` | `<com> <baudrate>` | 设置并连接串口 |
| `serial open` | - | 使用当前设置打开串口 |
| `serial input` | `<data>` | 发送字符串数据 |
| `serial sendarray` | `<count> [citer]` | 发送二进制数据 |
| `serial close` | - | 关闭串口 |

### 详细说明

#### serial set - 连接串口

```
serial set <com> <baudrate>
```

**参数说明：**
- `com`: 串口名称，如 `COM6`
- `baudrate`: 波特率，支持 `9600` 或 `115200`

**示例：**
```
>>> serial set COM6 115200
成功连接到 COM6，波特率：115200
开始持续监听串口数据...
```

#### serial open - 打开串口

```
serial open
```

使用之前 `serial set` 保存的设置重新打开串口。

**示例：**
```
>>> serial open
成功连接到 COM6，波特率：115200
开始持续监听串口数据...
```

#### serial input - 发送字符串

```
serial input <data>
```

**参数说明：**
- `data`: 要发送的字符串数据

**示例：**
```
>>> serial input Hello World
已发送数据：Hello World
```

#### serial sendarray - 发送二进制数据

```
serial sendarray <count> [citer]
```

**参数说明：**
- `count`: 发送字节数
- `citer`: 缓冲区选择，0=ownbuffer，1=otherbuffer（默认1）

**示例：**
```
>>> serial sendarray 16 0
发送成功：
十六进制: 48 65 6c 6c 6f 20 57 6f 72 6c 64 0a 00 00 00 00
字符串: Hello World
发送了 16 字节
```

#### serial close - 关闭串口

```
serial close
```

**示例：**
```
>>> serial close
Serial port closed
```

---

## FlashTool Flash/二进制文件工具

### 命令列表

| 命令 | 参数 | 说明 |
|------|------|------|
| `flash list` | - | 列出data目录下的bin文件 |
| `flash read` | `<file_num> <addr> <count>` | 读取文件数据到缓冲区 |
| `flash write` | `<file_num> <addr> <count> [citer]` | 将缓冲区数据写入文件 |
| `flash set` | `<filename> <filenum>` | 将文件绑定到指定序号 |

### 详细说明

#### flash list - 列出文件

```
flash list
```

列出 `./data` 目录下的所有 `.bin` 文件，最多显示10个。

**示例：**
```
>>> flash list
data目录下的bin文件：
[1] flash.bin (大小: 4096 字节)
[2] test2.bin (大小: 1024 字节)
```

#### flash read - 读取文件

```
flash read <file_num> <addr> <count>
```

**参数说明：**
- `file_num`: 文件序号（1-10），由 `flash list` 获取
- `addr`: 读取起始地址（偏移量）
- `count`: 读取字节数

读取的数据将存入 FlashTool 的 ownbuffer。

**示例：**
```
>>> flash read 1 0 256
读取成功：
十六进制: 48 65 6c 6c 6f ...
字符串: Hello ...
读取了 256 字节
```

#### flash write - 写入文件

```
flash write <file_num> <addr> <count> [citer]
```

**参数说明：**
- `file_num`: 文件序号（1-10），由 `flash list` 获取
- `addr`: 写入起始地址（偏移量）
- `count`: 写入字节数
- `citer`: 缓冲区选择，0=ownbuffer，1=otherbuffer（默认0）

**示例：**
```
>>> flash write 1 0 128 0
成功写入 128 字节到文件
```

#### flash set - 绑定文件序号

```
flash set <filename> <filenum>
```

**参数说明：**
- `filename`: 文件名
- `filenum`: 目标序号（1-10）

将指定文件绑定到序号，之后可用该序号操作文件。

**示例：**
```
>>> flash set myfile.bin 3
成功将文件 myfile.bin 绑定到序号 3
```

---

## StdioerTool 批量命令执行工具

### 命令列表

| 命令 | 参数 | 说明 |
|------|------|------|
| `stdioer pylist` | - | 列出stdioer目录下的py文件 |
| `stdioer buildlist` | - | 列出build目录下的txt文件 |
| `stdioer run` | `<filenum>` | 执行指定序号的文件 |
| `stdioer set` | `<filename> <filenum>` | 将文件绑定到指定序号 |

### 详细说明

#### stdioer pylist - 列出py文件

```
stdioer pylist
```

列出 `./stdioer` 目录下的所有 `.py` 文件。

**示例：**
```
>>> stdioer pylist
stdioer目录下的py文件：
[1] readone.py (大小: 512 字节)
[2] sendflashdata.py (大小: 1024 字节)
```

#### stdioer buildlist - 列出txt文件

```
stdioer buildlist
```

列出 `./build` 目录下的所有 `.txt` 文件。

**示例：**
```
>>> stdioer buildlist
build目录下的txt文件：
[1] sendflashdata.txt (大小: 2048 字节)
[2] serialtest.txt (大小: 512 字节)
```

#### stdioer run - 执行文件

```
stdioer run <filenum>
```

**参数说明：**
- `file_num`: 文件序号

执行指定序号对应的文件：
- `.py` 文件：使用 Python 执行，并检查是否有同名的 `.txt` 文件自动执行
- `.txt` 文件：逐行执行其中的命令，支持 `#` 注释，显示进度和执行时间

**示例：**
```
>>> stdioer run 1
进度: 25.0% (1/4)
执行命令: flash list | 时间: 0.0012s
  结果: data目录下的bin文件：
[1] flash.bin (大小: 4096 字节)
执行完成! 总命令数: 4 | 总时间: 0.5234s
```

执行完成后会自动在 `./log` 目录生成日志文件。

#### stdioer set - 绑定文件序号

```
stdioer set <filename> <filenum>
```

**参数说明：**
- `filename`: 文件名
- `filenum`: 目标序号（1-10）

**示例：**
```
>>> stdioer set mycommands.txt 5
成功将文件 mycommands.txt 绑定到序号 5
```

---

## SystemTool 系统工具

### 命令列表

| 命令 | 参数 | 说明 |
|------|------|------|
| `system close` | - | 关闭程序 |

### 详细说明

#### system close - 退出程序

```
system close
```

**示例：**
```
>>> system close
Closing program...
```

---

## 数据流与缓冲区机制

### 缓冲区设计

工具采用双缓冲区设计，实现 SerialTool 和 FlashTool 之间的数据共享：

```
┌─────────────────┐    otherbuffer     ┌─────────────────┐
│   SerialTool    │ ←───────────────→ │    FlashTool    │
│                 │                    │                 │
│  ownbuffer      │ ────────────────→ │  ownbuffer      │
│  (256 bytes)    │    otherbuffer     │  (256 bytes)    │
└─────────────────┘ ←───────────────→ └─────────────────┘
```

- `serial sendarray` 命令通过 `citer` 参数选择发送哪个缓冲区的数据
- `flash write` 命令通过 `citer` 参数选择从哪个缓冲区写入文件
- 缓冲区在初始化时相互引用，建立数据共享通道

### 数据流向示例

**从Flash读取并发送到串口：**
```
>>> flash read 1 0 256     # 读取文件到FlashTool的ownbuffer
>>> serial sendarray 256 0 # SerialTool使用自己的ownbuffer发送
```

**从串口接收并写入Flash：**
```
>>> serial sendarray 256 1 # SerialTool使用FlashTool的otherbuffer发送
>>> flash write 1 0 256 1  # FlashTool从自己的otherbuffer写入文件
```

---

## 完整使用示例

### 场景：刷写Flash数据

**步骤1：列出可用的bin文件**
```
>>> flash list
data目录下的bin文件：
[1] flash.bin (大小: 4096 字节)
```

**步骤2：连接串口**
```
>>> serial set COM6 115200
成功连接到 COM6，波特率：115200
开始持续监听串口数据...
```

**步骤3：读取Flash数据到缓冲区**
```
>>> flash read 1 0 256
读取成功：
十六进制: aa bb cc dd ...
读取了 256 字节
```

**步骤4：发送数据到设备**
```
>>> serial sendarray 256 0
发送成功：
十六进制: aa bb cc dd ...
发送了 256 字节
```

### 场景：批量执行测试命令

**步骤1：创建命令文件 `build/test.txt`**
```txt
# 测试脚本
flash list
serial set COM6 115200
serial input hello
```

**步骤2：列出并执行**
```
>>> stdioer buildlist
build目录下的txt文件：
[1] test.txt (大小: 128 字节)

>>> stdioer run 1
进度: 33.3% (1/3)
执行命令: flash list | 时间: 0.0015s
  结果: data目录下的bin文件：
[1] flash.bin (大小: 4096 字节)
...
执行完成! 总命令数: 3 | 总时间: 1.2345s
```

---

## 第三方依赖

| 库名 | 版本 | 说明 |
|------|------|------|
| pyserial | ≥3.0 | 串口通信支持 |

### 安装依赖

```bash
pip install pyserial
```

---

## 项目结构

```
tool/
├── tool.py           # 核心代码（主入口）
├── gui.py            # GUI界面（可选）
├── data/             # Flash.bin文件存储目录
│   └── *.bin
├── build/            # 命令脚本存储目录
│   └── *.txt
├── stdioer/          # Python脚本存储目录
│   └── *.py
└── log/              # 执行日志输出目录
```

---

## 运行方式

### 命令行模式

```bash
python tool.py
```

### 交互式使用

```
>>> serial set COM6 115200
成功连接到 COM6，波特率：115200
开始持续监听串口数据...
>>> flash list
data目录下的bin文件：
[1] flash.bin (大小: 4096 字节)
>>> _
```

### 批量执行模式

将命令写入 `.txt` 文件，使用 `stdioer run` 执行：

```bash
# 命令文件示例：build/sendflashdata.txt
flash list
serial set COM6 115200
serial sendarray 256 0
```
