# 赛题与数据

本比赛为“虚拟机调度及迁移”。赛题背景、输入格式、输出格式、约束条件和评分规则以公开数据包中的任务书为准：

```text
VmScheduling_Problem.pdf
```

请优先阅读任务书。Codabench 页面仅补充平台提交和运行约定。

## 公开文件

Files 页面中的 Public Data 包含：

```text
VmScheduling_Problem.pdf
training-1.txt
training-2.txt
```

`training-1.txt` 和 `training-2.txt` 是公开训练实例，文件格式与隐藏评测实例一致。

## 平台运行方式

评测时，平台会逐个读取隐藏 `.txt` 实例，并通过标准输入传给选手程序：

```bash
bash code/main.sh < instance.txt
```

选手程序需要将该实例对应的官方格式答案写到标准输出。平台会把输出保存为：

```text
prediction_result/<instance-name>.out
```

## 排行榜指标

排行榜主指标为 `Total Cost`，越低越好。该成本等于服务器采购成本与每日运行能耗成本之和。若输出格式或约束校验失败，该次提交会被判为无效，并得到一个极大的成本值。
