<p align="center">
  <img src="./assets/readme-banner.svg" alt="Mr.Li Writer - 写作.Skill，让想法变成文章">
</p>

# Mr.Li Writer

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![AI Writing](https://img.shields.io/badge/AI-Writing-blue)
![中文](https://img.shields.io/badge/中文-内容-red)
![Writing Assistant](https://img.shields.io/badge/Writing-Assistant-9cf)
![Markdown](https://img.shields.io/badge/Markdown-✓-green)
![HTML](https://img.shields.io/badge/HTML-Single--File-orange)
![WeChat](https://img.shields.io/badge/WeChat-公众号-07c160)
![Zhihu](https://img.shields.io/badge/Zhihu-知乎-0084ff)

Mr.Li Writer 是一个中文写作技能。给它一个想法、一段口述或几份材料，就可以开始写公众号文章、知乎回答、小红书笔记、网页或博客。已有稿件也可以只改一句。

[安装](#安装) · [快速开始](#快速开始) · [新闻链接写作](#从新闻链接写一篇公众号文章) · [同题多写与换作者](#同题多写与换作者) · [排版效果](#排版效果展示) · [分步接入](references/newsroom.md)

**给一条新闻链接，请它写公众号文章。** 默认写一篇完整的原创稿。需要快讯、摘要或指定字数，直接说。比如图书馆通知晚上九点闭馆，借书柜台仍在七点下班。下班后想借书的人，最关心的是哪一道门还开着。想还书的人，可能只需要知道自助还书机在哪儿。

**已有稿件，可以只改一句。** 口述只需拟题、分段，就说“原话都保留”。要改掉全文的公文腔，可以请它换个讲法，注明哪些话必须照录。作者、口吻和署名由你按篇指定。

**想去掉 AI 味，可以直接贴原稿。** 比如“这是我写给老同事的，帮我把空话删掉。拿不准的地方别替我打包票，玩笑照留。”如果有自己满意的旧稿，也可以附一小段让它听听你的口气。[看看同一件事由当事人和编辑分别怎么写](references/humanize-rules.md#同一份材料给两个人看)。这里关注表达和事实，无法根据文风鉴定作者身份，也不承诺任何检测分数。

假如原话是“会散了，我还把那把空椅子往桌子底下推了推。其实他都调走半年了。”只想去掉后面一段感慨，就说“这两句原样留着，从下一句开始改”。如果只是没拿准哪句多余，也可以让它先对着前后文读一遍。已经顺口的地方可以一字不改。

**交稿前，对着材料再读一遍。** 例如报名的人有三十个，到场人数还不清楚。即使数字抄对了，把标题写成“三十人到场”仍然有误。分步写作工具会提示这类疑点，遇到核不清的内容会退回修改。程序只能发现部分错误，事实归属和推论仍需结合原文判断。

**只有对话窗口也能用。** 把原文和委托一起发给助手，由它自行选题、写完和复读。打开网页、补查资料、运行脚本和发送附件各自需要客户端支持。安装技能不会自动启用这些能力，也不会授权发布。

## 20 秒看懂核心特点

如果你想先快速了解这个 Skill 解决什么问题、从哪里形成差异、适合怎么用，可以先看这个 [20 秒视频](https://raw.githubusercontent.com/NocodeMrLi/mr-li-writer-skill/main/assets/mr-li-writer-promo-silent.mp4)。

https://github.com/user-attachments/assets/70898d3b-9d74-4e0e-8013-cdc14cf4620d

<sub>视频仅用于说明本项目已写入README的定位、特点和使用边界。</sub>

> It identifies the reader's job, checks the material basis, applies only the innovation the topic needs, then creates platform-native Chinese content.

Mr.Li Writer 不是拼装式提示词。你可以把同一份材料交给它，写一篇给老读者看的公众号文章，再回答一个知乎上的具体问题。两边的读者想知道的事不同，开头、例子和讲到多细也会跟着变。

你可以只发一条新闻链接，让它写完一篇公众号文章。能读到全文时，它会自己选角度、拟标题、写正文、核对原文。碰上适合开玩笑的事，可以写得有趣些。遇到读者赶着办事，先让人看明白怎么办。文章怎么开场、哪里停下来多解释一句、说到哪儿收笔，都随这件事和读者而变。

比如一款软件刚加了个功能，别家去年就有。文章要是只讲这个功能多新鲜，用过的人读到这里就没兴趣了。获准联网且有检索工具时，助手会查旧版和同类产品，再看这次到底有什么不同。查不到可靠信息，就按手里能核实的材料写。

只有对话能力时，核心写作说明和自查方法都在 [SKILL.md](SKILL.md) 里。能读取文件时，还可以选读[写作对照](references/reading-notes.md)。接入脚本的客户端可以让另一次独立阅读推翻初选，也可以用你主动提供的往期稿件检查写法有没有重复。脚本不会自己翻找聊天记录。不同模型的成稿效果会有差异。

---

[查看自然写作升级报告和同题样稿](docs/writer-voice-upgrade.md)

## 适合谁

- 公众号、知乎、小红书、官网/网页、个人博客和个人 IP 内容创作者
- 需要把零散想法整理成完整文章的人
- 希望文章自然、有判断、不像 AI 生成稿的人
- 想节省资料检索、选题判断和标题策划时间的人
- 需要把 DOCX、PDF、图片或链接素材整理成可发布内容的人

---

## 能做什么

- **编辑路由**会先判断读者想了解什么。查报名时间的人可能只想看一行日期，纠结报不报的人还想知道要花多少钱、请几天假。
- **最低必要创新**。已经讲得很明白的事就直说。同题再写，回到素材找前一篇没说透的地方。
- **从哪儿讲起**，看这篇最值得读的是什么。两句能说清的通知可以直接报时间，人物故事也可以从一件小事说起。
- **标题策划**。大标题里答应读者讲的事，正文得讲清楚。小标题让人能直接翻到自己想看的那一段。
- **平台原生写作**：公众号写成文章，知乎写成回答 / 专栏，小红书写成原生笔记，官网/网页写成结构化网页内容
- **写出作者的判断**。保留作者在意的细节、愿意承担的取舍和说得出理由的质疑。材料里有反差，可以留一点幽默。遇到严肃题材，尊重当事人的处境。
- **同题多写**。对照这次任务里已有的稿件，比较各篇在问什么、拿什么说明、最后得出什么判断。只换标题或比喻，仍可能是同一篇。
- **保留原来写得好的地方**。段落之间读不顺，会把前后文放在一起看。少交代了一件事，就补上这件事。一句玩笑本来就好笑，留着原话就好。
- **去 AI 味写作**。上文已经说清是谁的经历，就不再专门提醒读者这只是个例。要把一个人的做法推荐给大家，得先看看别人的条件合不合适。
- **来源控制**：先判断来源主体，再判断页面文字和事实领域。官方/主管部门页面不会因为出现“培训、课程”等词被误判为商业来源；能否作为权威依据仍需与当前事实领域匹配。利益相关培训或服务机构只作内部线索，不在正文显名引流
- **交代出处**。谁说的、什么时候说的，影响判断就写清楚。检索记录、编辑意见和修改说明留在稿外。按要求保留必要披露。
- **多体裁覆盖**：支持公众号深度文、知乎回答、小红书笔记、行业解读、实用指南、情感生活等
- **平台化交付**：公众号使用完整组件库式内联 HTML 排版，小红书使用手机笔记卡片，官网/网页和博客使用对应预览
- **跨端稳定排版**：公众号目录、标题、金句和表格按 PC/手机预览自适应，短句可居中，长段落自然左对齐
- **检查表格**。表头尽量用熟悉的叫法。表里已经列过的数字，正文可以留出篇幅讲为什么、怎么办。
- **可靠文件交付**：公众号固定四件套，其他平台按原生发布方式决定两件或四件；文件检查只能进入 `DELIVERY_PENDING`，必须使用宿主原生附件或文件卡片发送真实文件并通过逐文件附件回执，出现 `DELIVERY_COMPLETE` 后才算交付完成

---

## 项目特点

### 1. 先做编辑判断，不让流程替代判断

同一个主题不一定需要立意创新。系统先判断读者是找答案、做选择、避风险、学方法、被理解还是看故事，再选择直给、微创新、视角转换或概念创新。能直接解决问题时就直接写，不为了显得深刻增加理解成本。

### 2. 创新有成本，也有停止条件

“最低必要创新”是本项目的核心原则。新角度只有在读者收益、材料支撑和平台价值都增加时才成立；标题优先兑现点击契约，而不是用陌生概念制造表面差异。

### 3. 保留作者自己的说法

“我妈说她不去了，过了一会儿又问，明早几点的车？”读到后半句，就知道这一趟她还惦记着。改成“母亲的态度有所转变”，话说得很规整，那点舍不得却读不出来了。日常的事可以这样讲。写通知、谈技术、写一段郑重的告别，各有各的说法。

一句话绕回来又补了半句，可能是作者怕读者白跑一趟。删掉它，字少了，提醒人的那份心也没了。改稿时会连着上下文读，保留有用的重复、停顿和玩笑。

**给素材时，告诉它哪句是你的话。** 可以把截图、转写、旧稿和一句想法一起给。标清哪部分只供参考、哪句话一定要留。没有样稿也可以写，技能不会把第三方经历搬到你身上。

> 把这两份公告写成公众号短文。周一他们把“撤销”收进二级菜单，周五又放了回来。我觉得这事挺好笑，就讲这件事。不要猜原因。只基于我给的资料写，其余选项自动匹配。

一段可能的正文如下。例子为虚构。

> 周一，他们把“撤销”藏进了二级菜单。
>
> 到了周五，他们撤销了这个决定。

整篇改稿时，告诉它哪份是你亲笔写的，哪份是照着材料代写的。亲笔写下的经历可以作依据。代写稿里哪怕写了“我用过”，也要回到材料里核实。一稿按事情的来龙去脉重新讲，一稿顺着原话修。再换到读者那头，连同原稿一起试读。有时初稿就很好，会原样留下。接入客户端时，[整篇编辑](references/newsroom.md#整篇编辑)通常需要四次模型调用。正文超过指定上限时，另用一次压缩篇幅，重新检查标题、原话、数字和引语。

客户端也可以按需启用两个入口。每篇使用独立目录，按 [整篇编辑](references/newsroom.md#整篇编辑) 的方式接续各阶段。

- `python3 scripts/writer.py 任务目录 --article-url` 只在 `brief.txt` 放一个正文网址。宿主按 `link-source` 提示读取原文，第一行写回原网址，后面附来源、日期和正文。脚本本身不联网，读不到原文就停止。
- `python3 scripts/writer.py 任务目录 --from-material` 从 `brief.txt` 读取委托，从 `source.txt` 读取材料。两个入口都由宿主在 `first-copy` 起稿，再按代写初稿核对，最后返回候选稿。不会创建发布状态。

如果客户端已经选好底稿，只改几处，`copy-desk` 还可返回 `{"base":"甲稿","edits":[{"old":"唯一的原文","new":"替换文字"}]}`。底稿可选原稿、甲稿或乙稿。各处都按同一底稿定位，有一处不符合要求就整组退回。原有的全文和照发回复仍然可用。

要是只想改一句，可以直接说“只改第二句，前后和标点都别动”。纯文字局部修改沿用认可稿，不会重新策划整篇文章。涉及新事实、平台迁移或正式文件时，仍要核对相应信息。

公众号排版从原稿读取标题。署名如有需要，单独放在一级标题下一段。原稿不写署名或互动语，排版器不会自作主张加上工具名和转发请求。详见[自然写作示例](references/humanize-rules.md)和[发布核对说明](references/publication-checks.md)。

账号、作者、署名和亲身经历分开处理。给作者设定一个职业，只影响他会注意哪些问题。要写“我试过”，还需要有真实的试用记录。公众号正文和小红书预览都可以不署名。

### 4. 同一想法会被写成不同平台的原生内容

在知乎回答问题，先对提问者的困惑说点有用的。写专栏，可以把一件事从头讲完。写小红书探店笔记，可以只说那顿饭吃得怎么样，想比较几家店时再列清单。公众号可做富文本排版，网站可按需要准备搜索标题和摘要，博客保留作者习惯的说法。

### 5. 研究过程不会污染读者正文

用户给的链接、文件、截图或原文是起点，不是终点。除非用户明确要求只基于已给资料写作，系统会继续补搜主题相关的最新、权威资料，再结合用户资料做判断。硬信息优先核对官方来源，第三方资料只在合适边界内辅助判断。正文保留来源、时点和不确定性。写作过程留在正文外，涉及产品技术、测试方法、必要披露时照实写。

### 6. 写作到交付闭环

项目不止生成文字，还校验标题策略、平台原文、HTML、复制预览和宿主附件是否真实存在。交付数量由平台属性决定：该排版时完整排版，不需要排版时不机械凑四件套。

---

## 安装

选择一个宿主能够发现的 Skills 目录进行安装。通用 Agent Skills 目录：

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/NocodeMrLi/mr-li-writer-skill.git ~/.agents/skills/mr-li-writer
```

Codex 专用目录：

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/NocodeMrLi/mr-li-writer-skill.git ~/.codex/skills/mr-li-writer
```

已经安装时，可以在对应目录更新：

```bash
git -C ~/.agents/skills/mr-li-writer pull
git -C ~/.codex/skills/mr-li-writer pull
```

其他支持 `SKILL.md` 的宿主，请将仓库放入该宿主声明的用户级或项目级 Skills 目录。宿主需要具备联网检索能力才能完成全网对比研究；没有联网工具时，Skill 会先说明能力边界，并在用户确认后才做基于已给资料的有限整理。

---

## 快速开始

```text
使用 $mr-li-writer，我想写"[你的主题]"，帮我判断这个方向值不值得写，再给我更好的立意。
```

Codex 可使用 `$mr-li-writer` 调用；采用斜杠命令的宿主可尝试 `/mr-li-writer`，也可以直接用自然语言明确要求使用 Mr.Li Writer。

---

### 在不同的 Agent 里写作

优先安装完整技能目录。支持读取 Markdown 的客户端可以直接读 [SKILL.md](SKILL.md)，按需打开相关参考文件。只支持对话时，可以把原始材料和写作要求一起发给它。读不了链接就贴正文。新闻稿里的试读和核实可以在同一段对话里完成，分步工具是可选的。网页阅读、运行脚本、排版和交付文件各自需要客户端提供相应能力。

写作方法不指定服务商，也不规定一篇文章要分几段。不同模型理解长材料、保留原话和判断证据的能力有差别。换环境后，建议先把熟悉的材料给它写一次，看看它有没有听懂你想说什么，再核对引语、数字和建议。

### 从新闻链接写一篇公众号文章

只想拿到一篇成稿，可以直接发“根据这份材料写一篇公众号文章”。资料足够时，从选角度、拟标题、开头到最后一句都由技能完成。你不必先想好观点、转折或段子。想保留自己的看法，顺手说给它听就行。

写完还会连着读段落。比如前面刚讲完全队拿了几块金牌，接下来就可以说其中几块是谁拿的。两句话已经接得上，就省去“接下来我想讲一个人”。

在能打开网页的客户端里，把新闻链接发过来，再说一句“根据这个链接写一篇公众号文章”。只要对话里的文字稿，可以直接从阅读原文开始。需要先看方案、做文件、排版或发布时，仍走原来的确认流程。给链接本身不代表授权发布。

有自己的看法就一起发来。比如同一家店调整了营业时间，原本常在下班路上过去的人关心还能不能赶上，带孩子的家长可能更关心周末开不开门。两个人得到的建议可以不同。要保留自己的话，直接注明哪些句子不能动。

碰到只显示摘要、需要登录或缺少图表的页面，技能会说明哪部分没读到。你也可以贴出正文。已用浏览器保存的 UTF-8 网页，可在技能目录试用下面的离线工具。

```bash
python3 scripts/read_article.py article.html --url "https://example.org/story"
```

它提取能识别的正文、段落、标题与部分来源信息。可选 `--focus "2 5"` 会另列原文的第 2 和第 5 段，全文仍在。工具不联网，不保证能读所有网站。需要对照可见原页核实日期、署名、引语和正文是否完整。

### 把话说得像自己

你可以直接给一段口述，哪怕说到一半岔了出去。比如“我知道你顺路，真知道。就是上回你来接我，绕了两个路口”。改成“明天不用接我了”，省了不少字，也容易让对方误会。要是你只想把“两个”改成“三个”，说一声就好。

写新稿时，作者、读者和素材都按这一次的约定来。文章写到哪里，语气可以跟着变。通知也可以有体谅人的话，随笔里该说清的时间地点照样要说准。没有指定开场、情绪顺序或结尾。多篇分别写，特别想留下的原句请标明。

只改几句，就把想改的地方圈出来。不必让整篇文章换一种腔调。要给人回条消息，也可以直接贴原话。比如一位读者问要不要买会员，让他犹豫的可能是额度不够，也可能只是想试一个新功能。建议会跟着他的处境变，费用和条件没写清的地方会提醒核实。

根据完整报道写文章时，技能会模拟一次试读。试读的作用是帮作者发现还有什么值得往下聊，不会把模拟消息当作真实来信。定稿时对照委托和原始资料，试读者的猜测不能当证据。只拿到图片说明时，不能假设看见了画面。核稿时会把标题和正文都放回原报道里看，尤其留意时间、人数、费用和适用条件。

接入公众号原创写作时，使用 `scripts.writer.compose(brief, source, respond)`。分别传入原始委托、核实过的报道和宿主的模型调用函数。可用 `lookup` 补查背景，用 `recent` 对照获准使用的往期文章。只能执行本地命令的助手可以按[本地命令如何接续](references/newsroom.md#本地命令如何接续)调用 `scripts/writer.py`。只支持对话的助手按 SKILL.md 直接写完。工具不绑定模型，网页阅读与检索能力由宿主提供。

想复读时，可以在技能目录运行下面的命令。

```bash
python3 scripts/lint_article.py 文章.md --platform 公众号 --flow-pass --compare-source 素材.txt
```

`--flow-pass` 暂时略过小标题，把上段末句和下段首句放在一起看。换成 `--reading-pass` 可以摘读小标题、整行加粗的文字、表头和带条件的句子。没有文字素材就去掉 `--compare-source 素材.txt`。这个选项会把部分数字和量词一起对照，如“两套”和“两件”。看到“报道没说”这类判断，会提醒回原文确认。即使数字没变，改写后的期限、倍数也需要核对起算时间和比较对象。它还会提醒你看看费用、用量、操作方向、亲历和承诺有没有依据。换个写法或把数字改成汉字也可能被标记。工具不改原文，事实和表达仍需自己判断。

### 同题多写与换作者

下面用一则虚构的图书馆通知演示。三种委托都可以直接改成自己的材料。

**同一位作者，写两篇不同的文章**

> 使用 $mr-li-writer，给社区公众号写两篇短文。图书馆下月起工作日闭馆时间从晚上七点延至九点，借书柜台仍在七点停止服务，自助还书机全天开放。只用这些材料。通知没提到的服务不要推断，其余选项自动匹配。第一篇写给下班后想借书的人，第二篇写给只想还书的人，讲讲有没有必要赶在闭馆前出门。两篇都署名小林。

**换一位作者，换一群读者**

> 仍用这张通知。这次换成一位做信息设计的编辑，写给图书馆同行，匿名。你会把哪两个时间放在一起？给一版你愿意贴在门口的文案，讲清理由。

**保留这篇的口吻，只改一处**

> 回到小林写的第一篇，只改第二段。读到这里我最想知道晚上八点还能办什么，先回答这句。其他段落和署名都保留。

如果已经写过同题稿，可以在同一对话里接着写，或把旧稿一并附上。新对话看不到旧稿时，可能再次选到相似的角度。旧稿里的假设和个人经历也不会自动成为下一篇的事实依据。

### 一篇里也能换语气

还是这家虚构的图书馆。社区编辑可以先把事讲准，再把话说得近一点。

> 下个月起，工作日晚上九点闭馆，借书柜台七点就下班了。
>
> 要是只想还书，倒不用从地铁站一路小跑。自助还书机全天开着。

要贴在门上，直接写开放时间就够了。写给刚下班的邻居，可以多留一句他们用得上的提醒。你也可以要求全文平实，或者只让某段轻松一点。转折和笑点都可省。润色时会分清作者有意的停顿和让人读不懂的表达。若只要求校对，改动就限于指定范围。

不同体裁的取材、叙事和口吻可以自由组合。想看背后的判断方法，参阅[叙事与语气](references/voice-and-narrative.md)。日常使用无需挑选分类或填写作者问卷。

### 材料相同，读者也相同，能写出不同的文章吗？

仍写给这群下班的邻居。有人想弄清晚上八点进馆还能办什么事。也有人对门口那张纸更感兴趣，想把“延长开放”几个字改到没人白跑为止。两篇能用同一批事实，读完记住的事却可以不同。

新稿有几处值得深写的细节时，可以先分别试写一小段，读一读哪段更有意思。几段各有发现又难分高下，支持 Python 的环境可以在本地抽选一段展开，抽选只用候选数量。可用的私密草稿区里只临时保留试笔，交稿后清理。没有合适的环境也能直接在对话中写。角度已定、要查一个时间或只改一句，直接按要求处理。

幽默也随内容走。邻居有空调侃自己跟柜台的下班时间合不来，门上的通知把时间写清楚就够了。独立起稿仍可能撞题。需要明确避开上次的写法，请带上旧稿或指出已经讲过的事。

---

## 工作流程

1. 接收标题、想法、素材、文件或参考链接，并把用户资料登记为种子资料。
2. 建立编辑路由：确认读者任务、材料是否足够、创新档位和增强级别；默认采用最低必要创新。
3. 在用户资料之外继续检索最新、权威、最匹配资料；硬信息必须完成官方/权威来源、最新核验和交叉核对。
4. 只有方向模糊、用户要求或同质化风险真实存在时，才进行两轮语境检索与方向校准。
5. 区分发布平台与内容目标，确认体裁、证据密度、说话位置和现实/虚构边界。
6. 设计标题的点击契约、开头、结构和正文，让材料推动文章往前走，不套用固定文章框架。
7. 对照素材检查归属和事实，再通读全文，修正具体问题并复核。
8. 按平台属性交付标题、原生正文和必要的排版文件；公众号固定四件套，其他平台不机械套用，并优先使用宿主原生附件。

---

## 使用示例

### 从一个模糊想法开始

```text
使用 $mr-li-writer，我想写"AI 会不会取代写作"，先帮我判断这个方向值不值得写，再给我更好的立意。
```

### 写公众号深度文

```text
使用 $mr-li-writer，写一篇公众号文章，主题是"为什么很多人越努力越焦虑"。
要求：先判断读者任务和创新是否必要，设计一个不套模板的开头，标题要适合公众号推送，正文去 AI 味、有判断，最后生成 HTML。
```

### 写知乎回答

```text
使用 $mr-li-writer，写一篇知乎回答：如何判断一个证书是否值得考？
目标读者：职场新人。
要求：开头要有代入感不要模板化，有检索、有反方、有选择标准，标题不要标题党。
```

### 写小红书笔记

```text
使用 $mr-li-writer，写一篇小红书笔记，主题是"新手第一次买空气炸锅怎么选"。
两个人吃饭，想一次烤够两人份的鸡翅，买之前要看哪些尺寸？给个短标题，带上相关话题标签。
```

### 写情感生活类文章

```text
使用 $mr-li-writer，写一篇"夫妻之间的保鲜剂"。
要求：开头用真实生活场景切入不要套话，正文不要大篇幅数据和专家，重点写具体场景、关系判断和可执行的小动作，语气去 AI 味。
```

### 基于素材扩展研究写作

```text
使用 $mr-li-writer，基于我提供的 DOCX 和参考链接，结合最新权威资料，整理成一篇公众号文章。
要求：保留必要事实，补充官方来源核验，去掉宣传腔，重新设计开头和标题，正文去 AI 味，最后生成 HTML 排版。
```

---

## 建议提供的信息

越明确，输出越贴近你的目标：

- 目标读者和发布平台
- 本篇由谁来写、是否署名、想保留的原话或样稿，以及可供对照的同题旧稿（选填）
- 内容目标：普通传播、GEO、SEO、转化销售或专业报告
- 想解决的问题或希望读者采取的行动
- 已有的核心观点、素材文件或参考链接
- 希望的文章气质：稳妥清晰、观点锋利、故事感更强、平台传播、高完成度深度
- 对开头风格的偏好（如直接、场景感、判断感）
- 标题的使用场景（如搜索、社交分发、公众号推送、小红书笔记标题）
- 是否允许出现品牌、公司、产品和人物名称
- 是否需要 Markdown、平台纯文本、SEO/GEO 元数据或单文件 HTML

---

## 发布平台与内容目标

推荐把“发在哪里”和“想达成什么”分开说：

发布平台：

- 公众号
- 知乎
- 小红书
- 官网/网页
- 个人博客

内容目标：

- 普通传播
- GEO / 生成式搜索优化
- SEO / 搜索引擎优化
- 转化销售
- 专业报告

例如：“发布平台：官网/网页；内容目标：SEO”比“写一篇 SEO 平台文章”更清楚。

---

## 平台交付样式

| 发布平台 | 平台原生正文 | 默认排版 | 默认文件交付 |
| :--- | :--- | :--- | :--- |
| 公众号 | Markdown 原稿 + 公众号富文本 | 必须 | 标题策略 + 正文原稿 + 干净 HTML + 复制预览 HTML |
| 知乎 | 回答 / 专栏 Markdown 或纯文本 | 不需要 | 标题策略 + 知乎原文；要求预览时增加两个 HTML |
| 小红书 | 可直接发布的纯文本笔记 | 不需要 | 标题策略 + 笔记原文；要求手机卡片时增加两个 HTML |
| 官网/网页 | Markdown 源稿 + 网页 HTML | 必须 | 标题策略 + 网页源稿 + 干净 HTML + 复制预览 HTML |
| 个人博客 | 取决于博客系统 | 条件式 | Markdown 博客默认两件；静态页或 HTML 发布时增加两个 HTML |

需要排版时，系统同时生成干净 HTML 和带复制功能的 HTML；不需要排版时，只交付符合平台的标题策略与原生正文，不机械凑四件套。用户手动指定交付样式时会尊重选择，但会提示明显不适配的平台风险。

选择知乎或小红书后，如果提示词里没有说明排版需求，Skill 会主动询问“是否需要 HTML 排版预览？”，并提前说明两种交付结果。用户已经明确选择，或明确说“不要询问、直接处理、自动匹配、本次全部你看着办”时，才会跳过询问并按平台默认值执行，避免用户以为会有排版却只收到原文。

### 执行中会确认什么

Skill 采用最低必要询问，不会把每次写作变成问卷。用户已经说清的信息不重复问；同一阶段缺少多个关键项时合并询问。平台交付样式依赖发布平台，因此平台未知时必须分两步，不能为了“一次问完”提前放入公众号或其他平台样式。

确认分三层：

- **必问**：发布平台、内容目标、创作方向、平台交付样式
- **条件问**：目标读者/阅读场景、立场边界、时效口径、来源边界、交付格式、篇幅深度
- **不默认问**：语气风格、开头方式、标题数量、是否要金句、是否要案例

不默认问不代表忽略，而是由 Skill 按平台、体裁和读者任务内部判断；用户主动指定时会尊重。

正式发布任务的必问项与条件触发项是硬门禁：必问项缺失时不会直接写正文、排版或交付；条件问一旦被当前任务触发，也会先确认再继续。系统不会用推荐项、平台默认值或历史默认值替代用户确认，除非用户在当前任务中明确说“自动匹配 / 不用问 / 直接处理 / 本次全部你看着办”。

局部授权不会被扩大解释：例如“标题可以自动匹配”“标题你看着办”“主题你看着办”“标签你来定”“主题直接处理”只代表对应部分可自动处理，不代表发布平台、内容目标、创作方向和平台交付样式都已确认。

Skill 还内置了长期记忆防火墙：长期偏好、宿主 memory、standing instruction、上次任务默认值或其他 skill 的使用习惯，不能替代本次 `mr-li-writer` 的确认。只有当前任务中用户明确授权“自动匹配 / 不用问 / 直接处理 / 本次全部你看着办”，才会进入自动匹配。

脚本层也有硬门禁。每个正式发布任务应先运行入口检查，确认缺失项后再抓取链接、检索资料、生成任务列表、写正文或排版：

```bash
python3 scripts/validate_task_intake.py --from-prompt "<用户原始输入>" --phase task-list --emit-question-card
```

如果入口检查阻断，Skill 会输出依赖安全的两阶段问题卡。发布平台未知时，第一轮只确认平台，并可同时确认内容目标和创作方向；这一轮不得创建平台交付样式选择器。平台选定后，第二轮只显示该平台的交付样式，例如知乎只显示回答、专栏及是否需要 HTML 预览，绝不会出现橄榄手记等公众号主题。两轮都保留“补充说明/自行输入”。智能体应直接使用脚本问题卡，不自行裁剪选项、不用长期记忆或平台默认值替用户确认。

入口脚本必须接收当前任务未经改写的用户原始输入，不能接收 Agent 自己生成的 brief、任务标签或“行业解读/公众号”之类摘要。素材来自公众号、文章讨论公众号运营、正文里出现平台词，都不是选择，也不代表用户选择了公众号；只有“发布平台选公众号”“写成知乎回答”“发到小红书”等明确选择动作才会确认平台。语义不清时保持未知并询问，避免不同 Agent 或模型根据单个关键词静默默认。

正式生成 HTML 或校验交付物时必须传入任务状态文件：

```bash
python3 scripts/validate_task_intake.py task-state.json --phase layout --platform 公众号
```

| 场景 | 必要确认 |
| :--- | :--- |
| 未指定平台 | 内容最终发布到哪里 |
| 未指定内容目标 | 普通传播、SEO/GEO、转化销售还是专业报告 |
| 创作方向不明确 | 给 3-5 个方向候选，并标注【最推荐】【次推荐】 |
| 公众号 | 使用哪个排版主题；可接受系统推荐，但需要用户确认 |
| 知乎 | 写回答还是专栏；是否需要 HTML 排版预览 |
| 小红书 | 清爽纯文本笔记还是手机卡片预览；偏种草、避坑还是收藏清单 |
| 官网/网页 | 普通网页、SEO-GEO 结构化、转化落地页还是专业报告页；是否有 CMS/模板约束 |
| 个人博客 | 使用 Markdown、CMS 富文本、静态 HTML，还是博客长文风格 |

用户明确说“不要询问、直接处理、自动匹配、本次全部你看着办”时，系统会按平台默认值继续，并在交付说明中写清实际选择。“标题你看着办”“主题你看着办”“标题不用问”“主题直接处理”“标签你来定”只算局部授权，不能扩大成全流程免确认。

当需要用户选择创作方向时，Skill 会给出 3-5 个候选，并标注【最推荐】和【次推荐】，帮助用户判断不同方向的读者任务、内容承诺和证据路径。

平台交付样式不是公众号专属。知乎、小红书、官网/网页和个人博客也会按平台属性确认对应样式；用户明确说“自动匹配 / 直接处理 / 不用问 / 本次全部你看着办”时才自动选择。

### 中断后继续任务

如果任务因为 token、模型切换、上下文压缩或宿主中断而恢复，用户说“继续”“继续完成任务”时，Skill 会先检查必要信息是否已经确认。只要发布平台、内容目标、创作方向、平台交付样式或触发的条件问仍缺失，就会先补问，不会把“继续”当作默认授权直接写作或排版。

---

## 公众号排版主题

公众号排版是 Mr.Li Writer 写作到交付闭环中的一个专用模块。视觉组件在本项目的平台路由、正文清理、表格转换、跨端防溢出和交付校验基础上，采用 [gzh-design-skill](https://github.com/isjiamu/gzh-design-skill) 的 6 套主题资源。当前共接入 109 个组件，可生成公众号编辑器使用的内联 HTML，并同时生成带“复制到公众号”按钮的预览页。

| 主题标识 | 中文名 | 适合内容 |
| :--- | :--- | :--- |
| `moyu-green` | 摸鱼绿 | 教程、测评、清单、工具盘点 |
| `red-white` | 红白色系 | 深度分析、观点、力量感话题 |
| `graphite-minimal` | 石墨极简风 | 设计、科技评论、专业观点 |
| `zen-whitespace` | 留白禅意风 | 随笔、极简生活、沉静表达 |
| `moyu-ticket` | 摸鱼票据风 | 工具对比、创意评测 |
| `olive-journal` | 橄榄手记 | 案例复盘、内刊手记、系统说明 |

如果用户没有指定主题，系统会先推荐适合的公众号主题；用户明确说“自动匹配”“不用问”或“直接处理”时才会自动匹配。正式生成公众号 HTML 时，脚本会要求使用已确认的具体主题并传入 `--theme-confirmed`；只有用户明确授权自动匹配，才允许使用 `--auto-theme-ok`。

公众号主题组件库位于：

```text
assets/gzh-design/references/
```

组件库覆盖封面、目录、章节标题、正文段落、引用、提示卡、标签、列表、数据/要点卡、图片、FAQ、时间线、作者签名和结尾互动等常用公众号排版区块。正式精排时会按文章类型选择对应主题和组件组合，而不是只做颜色替换。

---

## 排版效果展示

以下展示来自真实公众号排版预览。先看其中三个主题的长图，再看每个主题的局部细节。

<table>
  <tr>
    <td align="center" valign="top" width="33%">
      <a href="./assets/readme-showcase/red-white-long.jpg"><img src="./assets/readme-showcase/red-white-long.jpg" alt="红白色系长图预览" width="220"></a><br>
      <sub>红白色系 · 长图预览</sub>
    </td>
    <td align="center" valign="top" width="33%">
      <a href="./assets/readme-showcase/moyu-green-long.jpg"><img src="./assets/readme-showcase/moyu-green-long.jpg" alt="摸鱼绿长图预览" width="220"></a><br>
      <sub>摸鱼绿 · 长图预览</sub>
    </td>
    <td align="center" valign="top" width="33%">
      <a href="./assets/readme-showcase/olive-journal-long.jpg"><img src="./assets/readme-showcase/olive-journal-long.jpg" alt="橄榄手记长图预览" width="220"></a><br>
      <sub>橄榄手记 · 长图预览</sub>
    </td>
  </tr>
</table>

### 红白色系

<table>
  <tr>
    <td align="center" width="33%"><img src="./assets/readme-showcase/red-white-cover.jpg" alt="红白色系封面和开头" width="260"><br><sub>封面与开头</sub></td>
    <td align="center" width="33%"><img src="./assets/readme-showcase/red-white-table.jpg" alt="红白色系表格与数据模块" width="260"><br><sub>表格与数据模块</sub></td>
    <td align="center" width="33%"><img src="./assets/readme-showcase/red-white-section.jpg" alt="红白色系章节与提示卡" width="260"><br><sub>章节与提示卡</sub></td>
  </tr>
</table>

### 摸鱼绿

<table>
  <tr>
    <td align="center" width="33%"><img src="./assets/readme-showcase/moyu-green-cover.jpg" alt="摸鱼绿封面和目录" width="260"><br><sub>封面与目录</sub></td>
    <td align="center" width="33%"><img src="./assets/readme-showcase/moyu-green-content.jpg" alt="摸鱼绿正文和章节" width="260"><br><sub>正文与章节</sub></td>
    <td align="center" width="33%"><img src="./assets/readme-showcase/moyu-green-list.jpg" alt="摸鱼绿清单和要点卡" width="260"><br><sub>清单与要点卡</sub></td>
  </tr>
</table>

### 橄榄手记

<table>
  <tr>
    <td align="center" width="33%"><img src="./assets/readme-showcase/olive-journal-cover.jpg" alt="橄榄手记封面和开头" width="260"><br><sub>封面与开头</sub></td>
    <td align="center" width="33%"><img src="./assets/readme-showcase/olive-journal-content.jpg" alt="橄榄手记正文和提示模块" width="260"><br><sub>正文与提示模块</sub></td>
    <td align="center" width="33%"><img src="./assets/readme-showcase/olive-journal-ending.jpg" alt="橄榄手记结尾和互动区" width="260"><br><sub>结尾与互动区</sub></td>
  </tr>
</table>

---

## 脚本说明

核心脚本使用 Python 3.9 或更高版本的标准库即可运行；只有 DOCX、PDF 和图片素材提取需要下面列出的可选依赖。

### 素材提取

```bash
python3 scripts/extract_seed.py <file.docx|file.pdf|image.png>
python3 scripts/extract_seed.py <file.docx> --redact-term "需要隐藏的词"
```

按素材类型安装可选依赖。DOCX 用 `python-docx`，PDF 用 `pypdf`，图片识别用 `rapidocr_onnxruntime`。

```bash
python3 -m pip install python-docx pypdf rapidocr_onnxruntime
```

可以一次传入多份文件。某份文件缺少依赖或无法读取时，脚本会报告失败并继续处理其他文件。DOCX 内嵌图片识别失败时会保留可读正文并标明缺口。请核对标记，扫描页、图片里的数字和表格需要单独确认。`--redact-term` 可重复传入，按指定原文精确匹配，优先处理较长的词。

### 资料范围校验

正式发布任务中，用户提供链接、文件或截图时，Skill 会把它们当作种子资料，并继续补搜权威、最新和匹配资料。即使没有用户种子资料，只要涉及政策、考试、报名、资格、价格等硬信息，也必须核验来源。正式写作、排版或交付前，任务状态需要记录 `original_prompt`、`research_scope`，并在 `source_entities` 中逐一登记来源角色、事实适用范围、`authority_matched` 领域匹配状态和读者端可见性，再运行资料范围校验：

```bash
python3 scripts/validate_research_scope.py task-state.json --phase draft
python3 scripts/validate_task_intake.py task-state.json --phase draft
```

如果用户明确说“只基于我给的资料写 / 不再外查”，系统会按有限资料整理处理，并保留事实边界；否则不能只解析用户给的链接或文件就开始写正文。

商业利益相关来源的显名拦截词维护在 `references/commercial-source-terms.txt`，但词表只是一层回归防线，不是主要判断机制。统一的 `scripts/source_governance.py` 会先识别来源主体：政府、主管部门及已登记官方机构不会因为页面含“培训、网校、辅导、题库、课程、咨询”等字样被降级为商业来源；多个主体联合出现时，商业机构仍会被单独识别。权威来源能否具名支撑事实则继续由 `claim_scope` 和 `authority_matched` 约束。第三方信息无法由官方确认时，只能匿名、降低结论强度并明确“尚待官方确认”。

### 正文质量检查

正文检查会标出可能的套话、重复表达、异常署名、来源缺失等问题。用下面的可选参数核对署名和同题稿。

```bash
python3 scripts/lint_article.py new.md --byline 小林 --compare-with first.md --compare-with second.md
python3 scripts/lint_article.py anonymous.md --byline ""
```

`--byline` 核对单独一行的“文｜小林”。传空字符串检查是否遗留署名，省略参数则不检查。它不判断笔名背后是谁。`--compare-with` 可重复指定。它会对读首尾措辞和行文顺序，还会提示本篇与另外两篇是否总用假设、提问来开场。若例子确实是假设，保留标记，看看是否应该先回答读者的问题。详见[检查范围](references/lint-checks.md)。

按体裁和平台检查正文时，也可以使用以下选项。

```bash
python3 scripts/lint_article.py <article.md> --genre relationship-life --evidence-density low --impact-check
python3 scripts/lint_article.py <article.md> --genre policy-industry --evidence-density high --require-sources --impact-check
python3 scripts/lint_article.py <note.md> --platform 小红书 --mode xiaohongshu-note --genre platform-native --evidence-density low --impact-check
```

### 生成 HTML

```bash
python3 scripts/build_html.py <article.md> --list-themes
python3 scripts/build_html.py <article.md> --list-delivery-styles
python3 scripts/build_html.py <article.md> -o article-gzh.html --title "文章标题" --platform 公众号 -t red-white --theme-confirmed --task-state task-state.json
python3 scripts/build_html.py <article.md> -o article-gzh.html --title "文章标题" --platform 公众号 -t auto --auto-theme-ok --task-state task-state.json
python3 scripts/build_gzh_html.py <article.md> -o article-gzh.html --title "文章标题" -t moyu-green --theme-confirmed --task-state task-state.json
python3 scripts/build_html.py <note.md> -o note.html --title "笔记标题" --mode xiaohongshu-note --platform 小红书 --emit-pair --task-state task-state.json
python3 scripts/build_html.py <web.md> -o web.html --title "网页标题" --platform 官网/网页 --content-goal SEO --emit-pair --task-state task-state.json
```

正式排版需要传入 `--task-state`。省略 `--platform` 时，通用脚本会读取任务中已确认的平台。选择知乎 HTML 预览、小红书手机卡片或博客静态 HTML 时，用 `--emit-pair` 同时生成干净版和预览版。交付校验会根据已选样式要求提供两份 HTML。

新版公众号正文和通用脚本成对生成的 HTML 带有原稿的 SHA-256 摘要。正文改过后，请用新稿重新排版。没有原稿摘要的旧文件或自定义页面仍须逐项对照。

使用 Markdown 标注来源时，通用网页保留可点击的链接。公众号正文会把来源名称和网址一同排出来，复制后仍能看到地址。行内代码里的链接示例原样展示。

通用 HTML 支持 Markdown 图片语法，例如 `![说明](assets/example.svg)`，会转换为带说明文字的 `<figure><img><figcaption>` 结构。

公众号完整组件库渲染失败时，正式交付会阻断。`--allow-fallback-preview` 只允许临时预览或排查时使用，不能把 fallback 预览当成最终公众号排版交付。

正式公众号预览不得由 Agent 手写：干净 HTML 会携带完整组件库与主题标识，复制预览会携带模板版本、正文摘要，并通过 `ClipboardItem` 同时写入 `text/html` 与 `text/plain`。交付校验器会阻断只换主题颜色的简化页面、`writeText(innerHTML)` 导致的源码乱码，以及预览正文与干净 HTML 不一致的情况。无论使用 WorkBuddy、Codex、Claude Code、Cursor 或其他模型，都必须通过同一确定性生成与校验链路。

公众号文件交付包含四份文件。只在对话里写稿时无需生成这些文件。

- `title-strategy.md`：推荐标题、至少 2 个备选标题与选择理由
- `article-source.md`：可继续修改的 Markdown 正文
- `article-gzh.html`：用于校验和手动粘贴兜底的干净正文片段
- `article-preview.html`：浏览器打开后点击“复制到公众号”，再粘贴到公众号编辑器

公众号脚本会根据正文输出名自动生成预览页，例如 `article-gzh.html` 对应 `article-gzh-preview.html`；整理最终四件套时可统一命名为 `article-preview.html`。

公众号交付前会运行固定四件套校验，少任何一件都不会进入最终交付。其他平台先校验标题策略和平台原生正文；本次涉及排版时再用 `--layout` 要求干净 HTML 与复制预览 HTML。所有平台的正式交付校验还会自动执行正文质量门禁：生产流程泄漏、商业第三方冒充硬信息背书、未经核验的第一人称经历和无来源百分比会阻断；普通文风提醒仍作为非阻断警告。中高证据密度、研究解释类、政策行业类或专业报告会同时要求参考资料章节与可验证 URL。首次校验只输出 `ATTACHMENT_REQUIRED` 与 `DELIVERY_PENDING`，并以退出码 `3` 提醒 Agent 继续调用宿主原生附件/文件卡片能力；随后必须用附件工具的真实返回值形成逐文件回执，再带 `--attachment-receipt` 复验。只有退出码 `0` 且输出 `DELIVERY_COMPLETE` 才能结束任务。仅给工作区路径、代码样式文件名或文件表格不算交付；宿主不支持附件时保持 `DELIVERY_PENDING`，也不列路径让用户去工作区翻找。

公众号组件库检查：

```bash
python3 scripts/gzh_component_inventory.py .
python3 scripts/component_lint.py .
python3 scripts/validate_gzh_html.py article-gzh.html
python3 scripts/validate_delivery_bundle.py ./delivery --platform 公众号 --task-state task-state.json
python3 scripts/validate_delivery_bundle.py ./delivery --platform 知乎 --task-state task-state.json
python3 scripts/validate_delivery_bundle.py ./delivery --platform 官网/网页 --layout --task-state task-state.json
python3 scripts/validate_delivery_bundle.py ./delivery --platform 公众号 --task-state task-state.json --attachment-receipt attachment-receipt.json
```

### 项目自检

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q scripts tests
python3 scripts/gzh_component_inventory.py .
python3 scripts/component_lint.py .
python3 scripts/scan_sensitive.py
npm --prefix promo-video ci
npm --prefix promo-video audit --omit=dev --audit-level=high --registry=https://registry.npmjs.org
```

仓库内的 GitHub Actions 会在 Python 3.9、3.11 和 3.13 上重复执行 Python、组件与敏感信息门禁，并使用 Node.js 20 检查宣传片锁定依赖、生产依赖安全审计、生成器语法和 Sharp 原生模块加载。

涉及写作规则升级时，还应使用 [编辑效果评测规范](references/editorial-evaluation-protocol.md) 和 12 个[跨体裁种子题](tests/fixtures/editorial-routing-cases.md)做盲评与同题多跑。评测同时关注点击意愿、任务完成度、理解成本、可信度、活人感、信息增量和平台原生度；没有实际评测数据时，不宣称写作效果已经得到证明。

公众号正文采用内联样式、语义分行和跨端表格等兼容约束，并经过桌面与手机视口检查。表格在桌面宽度内完整展示；手机端 1～4 列优先自然换行且不横向滚动，5 列及以上才使用宽度有上限的局部滚动，避免为保持单行而把表格拉得过长。短金句和公式会按语义分行，长解释段落会保持自然左对齐。所有主题共用严格的读者标签白名单，未登记的内部能力名、后台生产词或编辑立场词会自动回退；标签仍需按文章内容选择，不能机械固定。微信公众号编辑器仍可能随版本调整过滤规则，重要文章发布前应在公众号后台分别完成手机端和 PC 端预览。

---

## 目录结构

```text
mr-li-writer-skill/
├── .github/workflows/
│   └── quality.yml
├── README.md
├── SKILL.md
├── LICENSE
├── NOTICE.md
├── agents/
├── references/
│   ├── delivery-protocol.md
│   ├── editorial-routing-protocol.md
│   ├── editorial-evaluation-protocol.md
│   ├── commercial-source-terms.txt
│   ├── ideation-protocol.md
│   ├── lint-checks.md
│   ├── platform-native-protocol.md
│   ├── research-protocol.md
│   ├── writing-rules.md
│   └── ...
├── scripts/
│   ├── writer.py
│   ├── story_research.py
│   ├── story_check.py
│   ├── verified_edits.py
│   ├── read_article.py
│   ├── extract_seed.py
│   ├── validate_task_intake.py
│   ├── validate_research_scope.py
│   ├── source_governance.py
│   ├── lint_article.py
│   ├── layout_support.py
│   ├── build_html.py
│   ├── build_gzh_html.py
│   ├── validate_gzh_html.py
│   ├── validate_delivery_bundle.py
│   ├── component_lint.py
│   ├── gzh_component_inventory.py
│   ├── scan_sensitive.py
│   ├── wrap_gzh_preview.py
│   └── ...
├── tests/
│   ├── test_regressions.py
│   ├── test_quality_gates.py
│   └── fixtures/
│       └── editorial-routing-cases.md
├── promo-video/
│   ├── package.json
│   ├── package-lock.json
│   ├── README.md
│   ├── scripts/
│   │   └── generate-promo-video.js
│   ├── mobile-preview/
│   │   └── index.html
│   ├── design-spec.md
│   └── final-review.md
└── assets/
    ├── readme-banner.svg
    ├── readme-showcase/
    └── gzh-design/
        ├── LICENSE
        ├── NOTICE.md
        ├── assets/
        │   └── preview-template.html
        └── references/  # gzh-design-skill 主题索引、公共组件和完整主题组件库
```

`promo-video/out/` 是本地渲染产物目录，不纳入版本控制；宣传视频源码、锁定依赖、FFmpeg 编码命令和制作说明均纳入仓库。复现步骤见 [`promo-video/README.md`](promo-video/README.md)。

---

## 许可证

项目原创部分采用 [MIT](LICENSE) © 2026 NocodeMrLi。

公众号排版主题与组件库来自 [gzh-design-skill](https://github.com/isjiamu/gzh-design-skill)，相关排版代码和派生部分遵循 [GNU AGPL-3.0](assets/gzh-design/LICENSE)，来源说明见 [assets/gzh-design/NOTICE.md](assets/gzh-design/NOTICE.md)。

文稿检查工具直接复用了 [human-writing 的部分检查代码](https://github.com/KKKKhazix/human-writing/blob/main/human-writing/scripts/check_prose.py)，并结合本项目的中文编辑流程做了调整。它会指出定语过长、段落开头反复、排比过密和比喻频繁变换的地方，供助手结合原文判断。有意的重复和真实的口头习惯可以保留。写作与改稿也借鉴了 [khazix-writer](https://github.com/KKKKhazix/khazix-skills/tree/main/khazix-writer) 和 [Humanizer-zh](https://github.com/op7418/Humanizer-zh)。作者身份和文章长短由本次委托决定。来源与许可见 [NOTICE.md](NOTICE.md)。
