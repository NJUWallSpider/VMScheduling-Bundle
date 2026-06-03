# 代码规范

参赛者需提交一个 zip 压缩包，压缩包内包含可直接运行的源码、入口脚本和必要的轻量级资源。平台会在统一 CPU 环境中解压并执行，不支持 Docker 镜像提交。

## 标准目录结构

zip 根目录应包含：

```text
project
|-- README.md
|-- code
|   |-- main.sh
|   |-- main.py / Main.java / main.cpp / ...
|-- user_data
|   |-- optional_lightweight_resources
```

`code/main.sh` 是必需文件。平台会进入提交根目录后执行：

```bash
bash code/main.sh < instance.txt
```

## 输入输出

程序必须从标准输入读取单个赛题实例，并将该实例的答案写到标准输出。

请勿依赖固定文件名读取测试数据；隐藏实例不会放入提交目录下的固定路径。

输出内容必须符合任务书中的官方答案格式，例如每日依次输出 purchase、migration 和部署结果。不要在标准输出打印调试日志；调试信息可写到标准错误。

## 入口脚本要求

- Python 方案可在 `code/main.sh` 中调用 `python` 或 `python3`。
- C/C++ 方案请在 `code/main.sh` 中完成编译，并运行可执行程序读取 stdin。
- Java 方案请在 `code/main.sh` 中完成 `javac` 编译或运行已构建 jar，并读取 stdin。
- 若程序需要参数，请直接写入 `code/main.sh`，不要依赖人工输入。
- 请勿在运行时访问网络或调用 GPU。

Python 示例：

```bash
#!/bin/bash
set -e
python3 code/main.py
```

## README

请在 `README.md` 中说明：

1. 算法思路和主要流程。
2. 使用的语言、依赖及版本要求。
3. 本地运行方式。
4. 如存在随机性，请说明如何固定随机种子。
