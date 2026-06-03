# 虚拟机调度及迁移基础提交样例

本目录是 Codabench 下载用的 starting kit。提交时请将本目录内容打包为 zip，或在此基础上替换 `code/` 中的算法实现。

zip 根目录必须包含 `code/main.sh`。不要进入 `code/` 目录后只压缩 `main.sh` 和源码文件。

平台运行时会把单个测试实例通过标准输入传给程序：

```bash
bash code/main.sh < instance.txt
```

程序必须将任务书规定格式的答案写到标准输出。

本样例使用一个非常朴素的策略：每个 add 请求都新购买一台可容纳该 VM 的服务器，不进行迁移。它只用于演示输入输出协议，并不是高质量算法。

本地测试：

```bash
bash code/main.sh < training-1.txt > training-1.txt.out
```
