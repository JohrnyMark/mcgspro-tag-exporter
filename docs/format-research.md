# .MCP 文件格式调研记录

调研日期：2026-12-23。结论分「已查证」与「未确认」两档，未确认项必须用真实样本工程验证，不凭记忆写死。

## 已查证

1. **`.MCP` 是 Microsoft Access（Jet/ACE）数据库格式。**
   - SuperWater925/mcgs-engineering-skill（MIT，支持 McgsStu `.MCS` / McgsPro `.MCP` 离线读写）明确写：离线数据库层使用 ACE；离线读写需要与 PowerShell 位数匹配的 Microsoft ACE OLEDB 16.0 或 12.0，优先 16.0。
     https://github.com/SuperWater925/mcgs-engineering-skill
   - 另一个 McgsPro 技能（针对 McgsPro 3.5.1.7267）同样称其为「Access 格式 MCP 工程」，且其只读 `inspect` 只需纯 Python 的 `access-parser`，写入才需要 Windows + 与 Python 位数匹配的 Access ODBC 驱动。
     https://skills.cat/skills/babel36acl/mcgs-mcp-editor-skill/mcgs-mcp-editor
   - 上述项目提到 Pro 工程约有 12 张表（「12 表读取」「12 张表的结构」），变量、窗口、控件等分别存表，部分内容为 BLOB 二进制记录。

2. **纯 Python 解析可行**：`access-parser`（Claroty Team82 开源，PyPI `access-parser`）纯 Python 解析 .mdb/.accdb，无外部二进制依赖，支持 Access 1995–2010 格式；已知限制：OLE 字段不支持、memo 字段只支持子集、仅在有限样本集上测试过。
   https://pypi.org/project/access-parser/

3. **McgsPro 自带导入导出覆盖不到变量点表**：设备信息、报警（XML）、配方（CSV）、多语言（XML）、指针变量有导入导出；实时数据库变量的完整点表导出是空白，这正是本工具的定位。社区文章也提到变量只能靠 Excel 批量导入建好、通道绑定仍需逐个手动，点表维护靠工程师自己在 Excel 里维护映射表。

## 未确认（需要样本工程验证）

- 变量（实时数据库数据对象）具体存在哪张表、表名是什么；
- 字段名与编码：变量名、类型（数值/开关/字符/组对象等如何编码）、初始值、注释、存盘属性分别在哪些字段；
- 变量与设备通道的绑定关系存在哪张表（地址/连接设备信息可能不在变量表本身，而在设备通道表里，导出地址列可能需要跨表关联）；
- 变量记录是否为 BLOB 二进制序列化（若是，需要按记录结构解包，而非简单读字段）——现有技能提到控件与部分对象是变长二进制记录，变量是否如此未确认；
- 不同 McgsPro 大版本（如 3.3 / 3.5）之间表结构差异；
- 工程是否可能带数据库密码/加密（Access 层），以及原厂「工程加密」是否影响离线读取；
- .MCP 的 Jet 版本（Jet3/Jet4/ACE accdb）与 access-parser 的兼容实测结果。

## 技术选型结论

**默认纯 Python（access-parser），ACE OLEDB 作 Windows 备选后端。**

理由：目标用户是工控工程师，装驱动、配 32/64 位是最常见的劝退点；只读导出不需要写能力，纯 Python 足够且跨平台、打包 exe 简单。若样本验证发现 access-parser 读不了某些版本（OLE/memo 限制），再切 pyodbc + ACE 后端兜底，接口层已抽象（见 `src/mcgspro_tag_exporter/backends.py`）。

## 风险

- 变量若为 BLOB 序列化，解析工作量显著上升，需逆向记录结构（参考现有技能的证据分层做法：以样本为准、未知字段保留报告）。
- 版本差异可能导致字段映射需按版本分支；`inspect` 模式就是为收集各版本表结构而设。
- 法律/合规：只读解析用户自己的工程文件做格式互操作，社区已有同类 MIT 项目；不分发厂商二进制、不含客户工程。README 已声明非官方。

## 样本验证（2026-12-23，McgsPro 3.5.1.6963）

用一份真实工程样本（内容保密，本文只记录结构）验证，结论推翻了
「变量在某张表里」的假设：

### 表清单（12 张用户表，Jet4，4096 字节页）

| 表 | 行数 | 字段 |
|---|---|---|
| Alarm | 0 | iAlarmID, iDataObjID, strNote, iPriority, iRepeateNum, bAlarmSave, iRelatePointID, iAlmBit, fLL, fL, fH, fHH, fValue, fVH, fVL, fVV, iSavePre, iSaveLast, iDeleteFlag |
| Data | 0 | iDataID, strName, strNote, strUnit, iDataType, bAutoSave, SaveSpan, iSaveSpanTime, AlarmObjID, ArgvObjID, strInitValue, fMaxValue, fMinValue, iPoint, IDs, iPosition, iUserNum, iDeleteFlag |
| DDEConnection | 0 | iID, iDataID, iDDEOut, iDDEIn, iDDEConnectionPoint, strDDEItem, iTemp1, iTemp2 |
| DDEConnectionPoint | 0 | iID, strName, lType, lbContext, iTemp1, iTemp2 |
| SecurityGroup | 30 | iID, iTemp1, iTemp2, strName, strNote |
| SecurityUser | 1 | iID, iTemp1, iTemp2, iAccessRight, strName, strPassword, strNote |
| Stgy | 1 | iStgyID, iDeleteFlag, iCompileFlag, strStgyName, strStgyComment, lbObjects |
| System | 23 | iID, strName, lbContext |
| Trigger | 3 | iID, lStgyID, lType, iTemp1, iTemp2, lbContext, strNote |
| WndControl | 1 | iID, iDeleteFlag, iCompileFlag, strName, strNote, lbObjects |
| WndDevice | 1 | iWndDevID, iDeleteFlag, iCompileFlag, strWndDevName, strWndDevComment, lbObjects |
| WndUser | 1 | iID, iDeleteFlag, iCompileFlag, strName, strNote, lbObjects |

字段类型（Access 类型码）：4=Long 整数、10=Text、12=Memo、
6=Single 浮点、11=OLE/BLOB、1=Boolean。例如 Data 表：
iDataID=4、strName=10、strNote/strUnit/strInitValue=12、
iDataType=4、SaveSpan/fMaxValue/fMinValue=6、IDs=11；
System.lbContext=11（BLOB）。

### 变量实际存储：System.ObjData BLOB

- `Data`、`Alarm`、DDE 两表只有表结构、0 行；变量、报警等对象
  序列化在 `System` 表的 BLOB 行里：`strName='ObjData'` 为实时
  数据库全部数据对象，`strName='MCGSVER'` 为版本字符串
  （UTF-16LE，如 `McgsPro 3.5.1.6963`），另有 TPCInfo、COMM_CFG、
  配方/图片/语言等行。
- ObjData 格式（MFC CArchive 风格）：
  - 头 12 字节：float32 格式版本（样本 12.0）+ uint32 载荷长度
    + uint32 变量数；
  - 每条记录：CString 变量名 → CString 注释 → CString 单位 →
    int32 类型编码 → 定长字段块（float32 + 7×int32 + CString +
    7×int32，对应 Data 表 bAutoSave/SaveSpan/AlarmObjID/IDs 等，
    逐字段语义未全部确认）→ CString 初始值 → 尾部（8 字节时间类
    字段 + int32 + int32 序号 + int32 来源标志 + 8 字节保留 +
    int32 报警标志；有报警时跟 11×int32 报警参数 + CString 报警
    注释 + 4 字节；最后 CString 尾字段）；
  - CString 编码：`FF FE FF` + 长度字节（0xFF 时后跟 uint16、
    0xFFFF 时后跟 uint32）+ UTF-16LE 文本。
- 类型编码（置信度高）：**1=开关型、2=数值型、3=字符型**。
  依据：样本中系统内建字符对象为 3、设备开关通道为 1、数值
  通道为 2。组对象编码样本未出现，仍未确认，代码对未知编码
  输出「未知类型(N)」不猜测。
- 设备/通道绑定不在 ObjData 记录内，疑在 `WndDevice.lbObjects`
  序列化块中（未解析）。样本变量名遵循「设备N_只读/读写<通道>」
  命名约定，工具据此拆连接设备/地址/读写方向，并在 extra 中
  标注来源为命名约定启发式；不合此约定的变量这两列为空。
- access-parser 纯 Python 可完整读取该样本（Jet4），无需 ACE 驱动。

### 仍未确认

- 组对象类型编码、组对象成员（IDs）结构；
- 定长字段块与尾部各 int 的逐字段语义（存盘属性、报警上下限等
  与 Alarm 表字段的对应关系）；
- WndDevice.lbObjects 中设备/通道绑定的真实结构（地址列目前靠
  命名约定，不是绑定关系本身）；
- 其他 McgsPro 大版本（如 3.3）ObjData 格式版本与结构差异；
- 工程加密/数据库密码时的影响；
- Data 表在何种版本/模式下会有行（疑似旧版或编译中间表，
  工具已支持有行时直接读）。
