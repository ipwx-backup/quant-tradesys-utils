## Quant-Tradesys Utils

这是 quant-tradesys 工具包，可以提供期货数据的读取、一些可视化工具等。

### 安装

配置 pip 镜像：

```bash
pip3 config set global.index-url https://mirrors.ustc.edu.cn/pypi/web/simple
```

安装或升级工具包：

```bash
pip3 install --upgrade git+http://192.168.0.7:12080/ipwx/quant-tradesys-utils.git
```

配置数据目录（修改 `/etc/quant-tradesys.yml`）：

```bash
cat | sudo tee /etc/quant-tradesys.yml << EOF
data_ns: tradesys
market_db:
  data_dir: /mnt/mfs/var/tradesys/data
EOF
```


### 访问期货数据库

#### 简单方法

读取 Tick 数据：

```python
from quant_tradesys_utils.dba import loadTicks

df = loadTicks('IF主力', since='2019-01-01', until='2019-01-04')
```

读取 Bar 数据：

```python
from quant_tradesys_utils.dba import loadBars

df = loadBars('IF主力', '1min', since='2019-01-01', until='today')
```

上面的读取可能会比较慢。这里提供第二种带缓存读取 Bar 数据的方法（但是不能指定起止点）：

```python
from quant_tradesys_utils.dba import cachedLoadBars

df = cachedLoadBars('IF主力', '1min')
```
