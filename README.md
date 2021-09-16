## Quant-Tradesys Utils

这是 quant-tradesys 工具包，可以提供期货数据的读取、一些可视化工具等。

### 安装

配置 pip 镜像：

```bash
pip3 config set global.index-url https://mirrors.ustc.edu.cn/pypi/web/simple
```

安装或升级工具包：

```bash
pip3 install --upgrade git+http://192.168.2.150:12080/ipwx/quant-tradesys-utils.git
```

配置数据目录（修改 `/etc/quant-tradesys.yml`）：

```bash
cat | sudo tee /etc/quant-tradesys.yml << EOF
data_ns: tradesys
market_db:
  data_dir: /mnt/mfs/var/tradesys/data
EOF
```

### 期货数据库

#### 合约名称

合约名称有两种：

* 真实合约名称，譬如 `IF2109.CFFEX` 表示 2021 年 9 月到期的 IF 合约；
* 虚拟合约名称，在历史上的不同日期分别映射到不同的真实合约上，包括：
  * 主力：当日同品种合约中，交易最活跃的合约。
  * 次主力：主力合约的后一个合约，一般是交易第二活跃的合约。
  * 前主力：前一个主力合约。

目前我们数据库中已存储的合约名称如下表所示：

| 品种              | 交易所          | 合约名称（示例）               |
| ----------------- | --------------- | ------------------------------ |
| 中证500指数（IC） | 中金所（CFFEX） | IC主力，IC次主力，IC2109.CFFEX |
| 沪深300指数（IF） | 中金所（CFFEX） | IF主力，IF次主力，IF2109.CFFEX |
| 上证50指数（IH）  | 中金所（CFFEX） | IH主力，IF次主力，IF2109.CFFEX |
| 10年期国债（T）   | 中金所（CFFEX） | T主力，T次主力，T2109.CFFEX    |
| 5年期国债（TF）   | 中金所（CFFEX） | TF主力，TF次主力，TF2109.CFFEX |
| 2年期国债（TS）   | 中金所（CFFEX） | TS主力，TS次主力，TS2109.CFFEX |

#### K 线频率

目前我们的数据库中支持以下 K 线频率：

* 低频：30s, 1min, 5min, 15min, 30min, 1h
* 日频：1d

#### 简单读取

读取 K 线数据：

```python
from quant_tradesys_utils.dba import loadBars
df = loadBars('IF主力', '1min', since='2019-01-01', until='today')
```

上面的读取可能会比较慢。这里提供第二种带缓存读取 K 线数据的方法（但是不能指定起止点）：

```python
from quant_tradesys_utils.dba import cachedLoadBars
df = cachedLoadBars('IF主力', '1min')
```

读取 Tick 数据：

```python
from quant_tradesys_utils.dba import loadTicks
df = loadTicks('IF主力', since='2019-01-01', until='2019-01-04')
```

获取主力合约对应的真实合约：

```python
from quant_tradesys_utils.dba import resolveVTSymbols
mappings = resolveVTSymbols('IF主力', since='2019-01-01', until='today')
```
