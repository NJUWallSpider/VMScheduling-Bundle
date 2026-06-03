请从 Files 页面中的 Starting Kit 和 Public Data 分别下载提交样例、公开训练实例和任务书。

排行榜主指标为 `Total Cost`，越低越好。Starting Kit 只提供一个保证格式可运行的基础样例，不代表推荐算法或竞争性 baseline。

测评环境使用 Ubuntu 22 操作系统，支持 C/C++、Java、Python 以及 Cmake、ninja 等构建工具。请自行编写 `code/main.sh` 便于测评机一键运行程序。

## 测评环境

为方便参赛者在线下复现和调试，测评环境信息如下：

- 镜像 ID：`sha256:39636853511be6270674633091162c23c56c639bca4af2b5731626d75b6b3ba7`
- 平台：`linux/amd64`
- 基础镜像：`codalab/codalab-legacy:py312`
- Python：`3.12.13`
- pip：`26.1.1`

### 系统工具

```text
gcc: 12.2.0
g++: 12.2.0
gfortran: 12.2.0
cmake: 3.25.1
make: 4.3
ninja: 1.11.1
OpenJDK/javac: 17.0.19
OpenMPI/mpirun: 4.1.4
GLPK/glpsol: 5.0
```

### Python 依赖

```text
PySCIPOpt==6.2.1
ortools==9.14.6206
pyomo==6.10.0
PuLP==3.3.2
mip==1.17.6
highspy==1.14.0
cvxpy==1.7.5
numpy==1.26.4
scipy==1.17.1
pandas==2.2.3
scikit-learn==1.5.1
networkx==3.6.1
numba==0.61.2
deap==1.4.4
simanneal==0.5.0
joblib==1.5.3
loky==3.5.6
dask==2026.3.0
distributed==2026.3.0
mpi4py==4.1.2
tqdm==4.67.3
```
