# Field Pitfalls — 实战踩坑（手册没写清的）

> 来源：D:/MirServer 服 LF/翎风引擎脚本实战。只收录**手册有命令但没有讲清、照着写仍会失败**的坑。
> 与 references/dialog-ui-layout.md 的区别：那是大对话框 owner/刷新机制；这里是与目录、缓存、空串相关的解析陷阱。
> 每条都标注「手册依据」与「实战结论」，凡手册无对应条款的均明确说明。

---

## A-1. #CALL 跨子目录不可靠（触发层直连例外）

### 现象（实战）
把功能脚本放进子目录后，从 QuestDiary 下的另一个脚本跨目录调用，全部失败：

- 3 级目录：大宏群服助手/功能/主页/助手主菜单.txt 等 —— 点击后窗口直接消失。
- 2 级目录：主菜单留在 QuestDiary/大宏群服助手/助手主菜单.txt，功能文件放 大宏群服助手/坐标记录/坐标记录.txt —— 坐标记录能进入但「返回主菜单」窗口消失；智能巡航、变性转职、杀怪点兑换点击后窗口直接消失。

规律：**同目录 #CALL 稳；从 QuestDiary 脚本再跨一层子目录 #CALL 不可靠。** 这与大对话框 owner 问题（见 dialog-ui-layout.md 坑1）是两个独立原因，别混淆。

### 例外：触发层直连可靠
QFunction-0.txt / QManage.txt 里直接 #CALL [\子目录\文件.txt] @标签 是可靠的。实证：咕咕鸡工具箱 QFunction-0.txt:30 [@ButtonClick200] → #CALL [\咕咕鸡功能\存销功能\咕咕鸡过滤.txt]，以及 QManage 登录脚本直连 \咕咕鸡功能\巡航挂机\...，二级目录长期工作正常。

### 正确做法
1. 功能文件与主菜单同目录，主菜单入口先 CLOSEMERCHANTBIGDLG 再 #CALL [\同目录\功能.txt]，功能文件首次开框 owner 才正确。
2. 若必须分目录：让 QFunction / QManage **直接** #CALL 到那个目录的脚本（每个功能一个独立 ADDBUTTON / Timer），不要在功能之间再跨目录转跳。
3. 移动目录后必须同步改两类路径：
   - #CALL [\新路径\...]
   - 脚本内 CheckTextList ..\QuestDiary\新路径\... 这类显式路径
   不需要改：以 Mir200\Envir\QuestDiary\ 为基准的 ..\..\..\..\通区文件\ 与 ..\EffectImageList.txt（见 A-3 的路径说明）。

### 手册依据
手册 028-CallEx支持多个同样的@地址.md 只说明 CALLEX 的标签解析，没有说明跨子目录路径的可靠性差异。**本条为实战结论，非官方条款。**

---

## A-3. Cache 同轮读回为空 + toggle 只判「否」

### 现象一：新角色第一次点击开关无效
新角色首次登录，脚本链：

~~~text
大宏巡航_开启功能.txt
  ISNEWHUMAN → 大宏巡航_记录.txt   （WriteCacheConfigFileItem 写入默认值 开启巡航功能1~5 = 否）
  NOT ISDUMMY → 大宏巡航_预加载.txt （ReadCacheConfigFileItem 读回 S$大宏_开启巡航功能1~5）
~~~

同一轮脚本内先写后读，读回的却是空值。后果：变量不是「否」也不是「是」，而是空。

### 现象二：toggle 只判「否」→ 空值被写成「否」
原写法：

~~~text
#if
Equal <$STR(S$开关N)> 否
#act
mov S$开关N 是
#elseact
mov S$开关N 否
~~~

空值 Equal 否 不成立 → 走 ELSEACT 设成「否」→ 界面图标不变，**玩家第一次点击没反应**；第二次点击时变量已是「否」，判断成立才设为「是」，表现为「点两次才勾上」。老角色因变量已是「是/否」，每次点击都正常，所以这个 bug 只在新角色出现。

### 三层修复（缺一不可）
1. **预加载开头先赋默认值**：在读 ini 之前无条件 mov S$大宏_开启巡航功能1~5 否，保证变量初始不是空。
2. **读后空值兜底**：ReadCacheConfigFileItem 之后用 CheckStringlength <$STR(S$开关N)> < 1 → mov S$开关N 否 兜底，防止读回空覆盖默认值。
3. **toggle 改对称双分支**：Equal 是 → 设否；#ELSEACT → 设是。这样空值也走「开启」，从逻辑上消除空值卡死。

### 路径基准说明（移动脚本目录时别改错）
- #CALL / 相对路径基准固定为 Mir200\Envir\QuestDiary\，**不随脚本所在子目录变化**。
- ..\..\..\..\通区文件\<SERVERNAME>\<USERID>_<USERNAME>.ini → D:\\通区文件\\...，换目录不用改。
- ..\EffectImageList.txt → Mir200\Envir\EffectImageList.txt，换目录不用改。
- 只有显式写了 ..\QuestDiary\某目录\文件 的路径才需要跟着改。

### 手册依据
- knowledge_base/chapters/191-读写配置项-读写ini配置项.md：Cache 命令「只在内存缓存，关闭引擎时才保存到 INI 文件内，引擎运行期间手动修改无效」——解释了同轮写后读的时序风险，但手册**没有**给「新角色首登读回空」和 toggle 空值卡死的修法。
- knowledge_base/chapters/788-扩展字符变量S和数字变量N.md：S$ 变量取值方式。
- CheckStringlength 语法见 build_log/_out/d4-compat.md:514。

---

## A-2. EXTRACTSTRING 空源串连锁报错（卡引擎）

### 现象
~~~text
[脚本错误] 脚本命令:EXTRACTSTRING NPC名称:QFunction ... 参数2:(空)
~~~
10 条连续的 ExtractString , <$Str(S$巡航地图配置N)> ... 在 ini 无记录时源串为空，一次性刷 10 条错误，**卡 M2 约 20 秒**。

### 根因
手册明确「字符串为空时报错，引擎要延时两秒」。每条空串 ExtractString 延时 2 秒，10 条叠加即 20 秒。

### 修复模式
读完后立刻对源串兜底，再 ExtractString：

~~~text
#act
ReadCacheConfigFileItem ... 巡航地图配置N <$STR(S$巡航地图配置N)>

#if
CheckStringlength <$STR(S$巡航地图配置N)> < 1
#act
MOV S$巡航地图配置N ,,,
~~~

逗号分隔的源串用 ,,, 作空记录占位，ExtractString 拆出三个空字段后各自再兜底（地图名写「无记录」等按需）。

### 易错点
插入兜底块时别把 ReadCacheConfigFileItem / ExtractString / SetStringBlank 卷进「配置N为空」的条件里，否则无条件读取丢失、变量永远空。兜底应作为**独立 #IF 块**放在读取之后。

### 手册依据
- 手册 EXTRACTSTRING 条款（空串报错 + 延时两秒）见 build_log/_out/d1-commands.md 命令清单。
- CheckStringlength 语法见 build_log/_out/d4-compat.md:514。
- 「空串连锁卡 M2」与 ,,, 占位兜底为**实战结论**，手册未给完整修法。
---

## A-4. #SAY 挂在条件 #IF 下 → 条件不成立时整页静默不显示（不报错）

### 现象（实战）
某个页面对话框 / 菜单入口「点了完全没反应」，但：
- M2 日志里没有任何 [脚本错误] / [脚本死循环]；
- 同一文件里其它入口都能正常打开；
- 往往换个角色 / 换个档位数值就能打开（看起来像「角色数据坏了」）；
- 该页背景图常与主菜单是同一张，#SAY 被跳过时画面不变，更像「客户端没反应」。

实证案例：D:/MirServer/Mir200/Envir/QuestDiary/大宏群服助手/助手主菜单.txt 的 [@大宏_SD_界面]。末段是
~~~text
#IF
SMALL <$STR(T444)> 1        ; 只有 T444<1（①档/0）为真
#ACT
MOV S$大宏_SD_刀刀货币档名 档位① ...
#SAY                        ; ← 整个面板内容挂在这个 #IF 块下面
...（面板全部 <&Text> 内容）...
~~~
结果：T444=0 能开；T444=1/2（SMALL 1 1、SMALL 2 1 为假）整段 #SAY 被跳过 → 面板一字不显示、且无报错。

### 根因
LF 中「#IF 条件 / #ACT 动作 / #SAY 显示」属于同一个动作块：条件不成立时，#ACT 与 #SAY 一起被跳过，并且不写日志、不报错。如果 #SAY 前面紧挨着一个业务条件 #IF（档位、开关、等级判定等），就会形成「只有该条件成立时才显示整页」的假象。

### 正确做法
- 若 #SAY 应「无条件显示」：必须在 #SAY 前另起一个空 #IF（恒真）块，例如
  ~~~text
  ;...业务条件块...
  #IF
  SMALL <$STR(T444)> 1
  #ACT
  MOV S$大宏_SD_刀刀货币档名 档位① ...
  #IF
  #SAY
  ...面板内容...
  ~~~
  让 #SAY 归属这个空 #IF（恒真），任何档位都会渲染。
- 不要把 #SAY 留在业务条件 #IF 的 #ACT 之后当作「顺带显示」。
- 编写大对话框页面时，先确认「#SAY 前面最近的 #IF 是什么、成立条件是什么」。

### 排查方法（整页/整菜单「打不开」固定按此顺序）
1. 点击是否进入标签：入口标签首行加 SENDMSG 探针，确认有输出。
2. 是否执行到 #SAY：#SAY 前加探针/临时 SENDMSG，区分「没进标签 / 进了没到 #SAY / 到了没显示」。
3. #SAY 归属哪个 #IF、该条件此刻真假：不挂在恒真块上的 #SAY 一律怀疑。
4. 最后才查资源编号/背景图/大对话框 owner。
- 用现象反推唯一变量：如「0 能开、1/2 不能」，先在脚本里找「唯一会因 0 vs 1/2 产生真假差异的条件」（本例就是 SMALL <$STR(T444)> 1），再顺着「它为假会跳过后面的什么」看，立刻能发现 #SAY 挂在它下面。
- 区分两类静默：有 [脚本错误] = 命令报错中断；无报错但功能没反应 = 被 #IF 跳过或根本没执行到，只能靠控制流自查/探针，不能靠日志。

### 手册依据
- 手册只讲 #IF/#ACT/#SAY 的用法，没有专门条款说明「#SAY 紧跟业务 #IF、条件不成立时整段显示被静默跳过」；本条为实战结论。
- 相关参考：references/dialog-ui-layout.md（大对话框 owner）；references/script-deadloop-debugging.md（控制流排查思路）。
