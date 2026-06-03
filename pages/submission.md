# 提交说明

本比赛采用源码 zip 提交方式。参赛者需将完整源码、脚本和必要的轻量级资源打包为一个 zip 文件提交；平台会在统一 CPU 测评环境中解压并运行代码，不支持上传 Docker 镜像。

测评环境支持 C/C++、Java、Python 语言，以及常见 Python package。不支持调用 GPU 进行深度学习，请勿提交依赖 GPU 或在线网络访问的程序。

## 提交文件结构

zip 解压后应包含如下结构：

```text
project
|-- README.md
|-- code
|   |-- main.sh
|   |-- main.py / Main.java / main.cpp / ...
|-- user_data
|   |-- ...
```

请注意压缩层级：zip 根目录下必须能直接看到 `code/main.sh`。不要进入 `code/` 目录后只压缩 `main.sh` 和源码文件，否则平台解压后找不到入口脚本。

## 运行与输出

平台会对每个测试实例执行：

```bash
bash code/main.sh < instance.txt
```

选手程序应从标准输入读取该实例，并将结果写到标准输出。平台会保存为：

```text
prediction_result/<instance-name>.out
```

标准输出只能包含任务书规定的答案内容。调试日志请写到标准错误，避免影响评分器解析。

## 本地自测

下载 Public Data 后，可用公开实例测试：

```bash
bash code/main.sh < training-1.txt > training-1.txt.out
```

## 资源与限制

- 每个测试实例的运行时间限制为 90 秒，超时会判为无效提交。
- 程序应仅使用 CPU 资源。
- 运行过程中不可访问网络。
- 请控制标准错误日志量，不要打印隐藏测试数据。
- 需要的轻量级模型或中间资源可放在 `user_data/` 下随 zip 一起提交。
