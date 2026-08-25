"""
app.chunk 对外 API 完整 Demo
==================================

运行方式：
    # 方式一：直接执行（会调用默认便捷函数）
    python app/chunk/demo_api.py

    # 方式二：在项目根目录用模块方式运行（推荐，避免 import 路径问题）
    python -m app.chunk.demo_api
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from typing import Any, Dict

# 确保项目根在 sys.path 中，用于直接脚本执行
_PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..")
)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


# ======================================================================
# 四种典型示例文本
# ======================================================================

FAQ_TEXT = """\
Q: 如何重置登录密码？
A: 请在登录页点击「忘记密码」，输入注册邮箱后点击发送，我们会向您的邮箱发送重置链接，有效期为 24 小时。

Q: 系统支持哪些支付方式？
A: 当前支持支付宝、微信支付、银联借记卡和信用卡；企业客户可申请对公转账和月结结算。

问：如何联系客服？
答：您可以通过以下任意一种方式联系客服团队：
1. 在线客服：登录系统后点击页面右下角「客服」按钮（工作日 9:00-18:00）
2. 服务热线：400-888-8888
3. 客服邮箱：support@example.com
"""


PYTHON_CODE = """\
import os
from typing import List, Dict, Optional

def load_documents(paths: List[str]) -> Dict[str, str]:
    \"\"\"批量加载文档内容\"\"\"
    result: Dict[str, str] = {}
    for p in paths:
        if not os.path.exists(p):
            continue
        try:
            with open(p, "r", encoding="utf-8") as f:
                result[p] = f.read()
        except UnicodeDecodeError:
            with open(p, "r", encoding="gbk") as f:
                result[p] = f.read()
    return result


class DocumentProcessor:
    \"\"\"文档处理器：清洗 + 去重 + 统计\"\"\"

    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.min_length = self.config.get("min_length", 10)

    def clean(self, text: str) -> str:
        text = text.strip()
        lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
        return "\\n".join(lines)

    def process_batch(self, docs: Dict[str, str]) -> Dict[str, Dict]:
        out = {}
        for name, content in docs.items():
            cleaned = self.clean(content)
            out[name] = {
                "content": cleaned,
                "chars": len(cleaned),
                "valid": len(cleaned) >= self.min_length,
            }
        return out
"""


POLICY_TEXT = """\
员工信息安全管理制度

第一章  总则
第一条  为保护公司及员工个人信息安全，规范信息处理流程，根据《个人信息保护法》等法律法规，结合公司实际，制定本制度。
第二条  本制度适用于公司全体员工、外包人员及访问公司信息系统的第三方人员。
第三条  信息安全工作遵循「谁主管谁负责、谁使用谁负责」的原则。

第二章  账号与密码管理
第四条  所有员工必须使用公司统一分配的账号登录信息系统，严禁转借、共用账号。
第五条  密码长度不少于 10 位，须包含大小写字母、数字和特殊字符；每 90 天必须更换一次。
第六条  首次登录后必须强制修改初始密码，禁止使用最近 5 次历史密码。

第三章  数据访问与传输
第七条  敏感数据必须通过加密通道（HTTPS/VPN）传输，禁止通过公网明文传输。
第八条  访问敏感数据实行最小权限原则，每季度进行一次权限审计。
第九条  严禁将涉密数据下载至个人设备；因工作需要下载的须经部门负责人审批并记录备案。

第四章  罚则与附则
第十条  违反本制度的员工，视情节轻重给予警告、记过、解除劳动合同等处分；构成犯罪的，依法追究刑事责任。
第十一条  本制度由信息安全部负责解释，自发布之日起施行。
"""


LONG_REPORT_TEXT = """\
# 2025 年度技术治理报告

## 一、年度概述
2025 年，公司围绕「降本增效、安全合规」两大主题，在基础设施、研发效能、数据治理、信息安全四个维度持续推进技术治理工作。全年共完成 37 项专项治理，覆盖核心业务系统 28 个，涉及跨部门团队 12 个，整体治理达成率 94%。

## 二、基础设施治理
在基础设施层面，完成了 3 个自建机房向云上迁移，共涉及 217 台物理机和 430 台虚拟机。通过混合云弹性调度，全年节省资源成本约 23%，同时 P95 响应时延从 480ms 下降至 290ms。存储方面，推行冷热分层策略，冷数据采用对象存储归档，整体存储成本下降 31%。网络侧，统一了南北向出口，接入 DDoS 高防和 WAF，全年拦截异常流量 18 亿次，核心域名可用性达到 99.992%。

## 三、研发效能治理
研发治理聚焦 CI/CD、代码质量和协作流程。引入新的流水线引擎后，平均构建时间从 14 分钟下降到 6 分钟；引入静态分析和门禁机制，线上故障率同比下降 42%。代码评审覆盖率从 71% 提升至 96%，技术债偿还进度达到年度目标的 118%。

## 四、数据治理
在数据治理方面，建设了统一元数据中心，梳理数据资产 1356 项，完成 6 个核心主题域的数据标准落地。数据质量规则累计上线 520 条，数据异常发现时效从 T+1 提升到小时级。敏感数据分级覆盖达到 100%，并在数据出口侧统一接入脱敏策略。全年共组织数据治理培训 8 场，覆盖员工 620 人次。

## 五、信息安全治理
2025 年完成 ISO 27001 和等保三级复审。全年组织渗透测试 4 轮，发现高危漏洞 19 个，全部在 7 个工作日内完成修复。全员信息安全考核通过率 98.4%，钓鱼演练点击成功率从年初 12% 下降至年末 2.3%。数据防泄漏系统累计覆盖终端 3200 台，拦截异常外传事件 127 起。

## 六、2026 年展望
2026 年，我们将继续深耕「成本、效率、安全、合规」四个方向，重点推进 FinOps 精细化成本管理、LLM 研发效能平台、数据资产入表合规和零信任架构落地四项重点工程。
"""


# ======================================================================
# 辅助函数
# ======================================================================
SEP = "=" * 78
SUB = "-" * 78


def _print_header(title: str) -> None:
    print()
    print(SEP)
    print(f"  {title}")
    print(SEP)


def _print_sub(title: str) -> None:
    print()
    print(f"  · {title}")
    print(SUB)


def _preview_chunks(result: Dict[str, Any], preview: int = 3) -> None:
    """简要打印 chunk 结果，避免刷屏。"""
    chunks = result["chunks"]
    print(
        f"  doc_type = {result['doc_type']!r:<10}  "
        f"confidence = {result['classification_confidence']:<4.2f}  "
        f"strategy = {result['strategy_used']!r}  "
        f"splitter = {result['splitter_type']!r}  "
        f"chunk_count = {result['chunk_count']}  "
        f"latency = {result['latency_ms']} ms"
    )
    if result.get("needs_review"):
        print("  ⚠  needs_review = True  （置信度不足，建议人工审核）")
    print(
        f"  params: size={result['parameters']['chunk_size']}  "
        f"overlap={result['parameters']['chunk_overlap']}  "
        f"extra={json.dumps(result['parameters']['extra_params'], ensure_ascii=False)}"
    )
    print(f"  quality: {json.dumps(result['quality'], ensure_ascii=False)}")
    for i, chunk in enumerate(chunks[:preview], start=1):
        content = chunk["content"].replace("\n", "↵ ")
        # 只预览前 120 个字符
        preview_text = content[:120] + ("…" if len(content) > 120 else "")
        print(f"    Chunk {i}/{len(chunks)}: {preview_text}")
        if chunk.get("metadata"):
            meta = {
                k: v
                for k, v in chunk["metadata"].items()
                if k in {"splitter_type", "strategy_name", "chunk_type", "question", "parent_id", "header"}
            }
            if meta:
                print(f"      meta: {json.dumps(meta, ensure_ascii=False)}")
    if len(chunks) > preview:
        print(f"    ... ({len(chunks) - preview} 更多 chunks 省略)")


# ======================================================================
# Demo 主体
# ======================================================================
def demo_1_quick_functions() -> None:
    """Demo 1：便捷函数 chunk_text / classify / list_strategies"""

    _print_header("Demo 1：便捷函数（chunk_text / classify / list_strategies）")

    # --- 1.1 FAQ 文本：应该命中 FAQ_QA 策略，抽取问答对 ---
    _print_sub("1.1 FAQ 文本 → 预期策略 faq_qa (qa_extractor)")
    from app.chunk import chunk_text

    result = chunk_text(FAQ_TEXT, file_path="help/faq.md")
    _preview_chunks(result)

    # --- 1.2 Python 代码：应该命中 code_ast 策略 ---
    _print_sub("1.2 Python 代码 → 预期策略 code_ast (code_ast splitter)")
    result = chunk_text(PYTHON_CODE, file_path="src/processor.py",
                        metadata={"source": "github", "module": "doc_loader"})
    _preview_chunks(result)

    # --- 1.3 制度规范：应该命中 policy_hierarchical (层级父子块) ---
    _print_sub("1.3 制度规范文本 → 预期策略 policy_hierarchical (hierarchical)")
    result = chunk_text(POLICY_TEXT, file_path="docs/信息安全制度.md")
    _preview_chunks(result, preview=4)

    # --- 1.4 长报告：应该落到 semantic_smart 或 default_recursive ---
    _print_sub("1.4 技术报告长文 → 预期语义 / 默认递归策略")
    result = chunk_text(LONG_REPORT_TEXT, file_path="annual_report_2025.md",
                        metadata={"year": "2025", "owner": "tech_governance"})
    _preview_chunks(result, preview=5)

    # --- 1.5 手动指定 doc_type：跳过自动分类 ---
    _print_sub("1.5 手动指定 doc_type='faq'，跳过自动分类")
    result = chunk_text(FAQ_TEXT, doc_type="faq")
    print(
        f"  classification_method = {result['classification_method']!r}  "
        f"(manual_override 表示使用了用户指定类型)"
    )
    _preview_chunks(result, preview=1)

    # --- 1.6 直接用 force_strategy 强制某个策略 ---
    _print_sub("1.6 强制使用 default_recursive 策略（忽略路由结果）")
    result = chunk_text(POLICY_TEXT, force_strategy="default_recursive")
    print(f"  strategy_used = {result['strategy_used']!r}")
    _preview_chunks(result, preview=2)

    # --- 1.7 仅 classify：不做分块 ---
    _print_sub("1.7 调用 classify() 仅看分类结果，不做分块")
    from app.chunk import classify

    for label, text, fp in [
        ("Python 代码", PYTHON_CODE, "x.py"),
        ("FAQ 文本", FAQ_TEXT, "faq.md"),
        ("制度文本", POLICY_TEXT, "policy.docx"),
        ("长报告", LONG_REPORT_TEXT, "report.md"),
    ]:
        res = classify(text=text, file_path=fp)
        print(
            f"    [{label:8}] category={res['category']!r:<10}  "
            f"sub={res['sub_category']!r:<10}  "
            f"confidence={res['confidence']:.2f}  "
            f"method={res['method']!r:<16}  "
            f"suggested_strategy={res['suggested_strategy']!r}  "
            f"needs_review={res['needs_review']}"
        )

    # --- 1.8 查看当前内置策略 / 路由规则 ---
    _print_sub("1.8 list_strategies() / list_rules()")
    from app.chunk import list_strategies, list_rules

    print("  已注册策略：")
    for s in list_strategies():
        print(
            f"    - {s['name']:<22} splitter={s['splitter_type']:<18} "
            f"size={s['chunk_size']:<5} overlap={s['chunk_overlap']:<4} "
            f"extra_keys={list(s['extra_params'].keys())}"
        )
    print()
    print("  路由规则（按优先级）：")
    for r in list_rules():
        print(
            f"    priority={r['priority']:>3} → strategy={r['strategy_name']:<22}  "
            f"match_mode={r['match_mode']!r}  "
            f"conditions= cats:{r['doc_categories']}  exts:{r['file_extensions']}  "
            f"patterns:{len(r['content_patterns'])}"
        )


def demo_2_service_instance() -> None:
    """Demo 2：ChunkService 可复用实例 —— 自定义策略 & 路由 & 统计"""

    _print_header("Demo 2：ChunkService 实例化用法（自定义策略+路由+统计）")
    from app.chunk import ChunkService

    # 2.1 创建实例，关闭 LLM/BERT（避免缺失依赖），启用动态调参
    _print_sub("2.1 创建 ChunkService 实例")
    service = ChunkService(
        enable_dynamic_tuning=True,
        enable_classifier=True,
        # 如需启用 LLM / BERT 分类层，填入以下参数：
        # llm_api_key=os.getenv("LLM_API_KEY"),
        # llm_api_base_url=os.getenv("LLM_BASE_URL"),
        # bert_model_path="/path/to/bert_classifier",
    )
    print("  已创建实例，enable_dynamic_tuning=True")

    # 2.2 注册自定义策略：针对「法律/制度」的分层策略
    _print_sub("2.2 register_strategy() 注册自定义策略 legal_hierarchy")
    service.register_strategy(
        name="legal_hierarchy",
        splitter_type="hierarchical",
        chunk_size=300,
        chunk_overlap=50,
        extra_params={
            "parent_chunk_size": 2000,
            "header_splitters": [("第.+章", 1), ("第.+条", 2)],
        },
        min_chunk_length=20,
        max_chunk_length=3000,
    )
    # 2.3 添加一条高优先级路由：匹配"第X章/第X条"的内容 → legal_hierarchy
    _print_sub("2.3 add_route_rule() 添加高优先级路由规则")
    service.add_route_rule(
        strategy_name="legal_hierarchy",
        content_patterns=[r"第[一二三四五六七八九十百千\d]+章", r"第[一二三四五六七八九十百千\d]+条"],
        file_extensions=[".docx", ".pdf"],
        priority=999,  # 比默认规则更高
        match_mode="any",
    )
    print("  已添加：匹配制度风格正则 → legal_hierarchy (priority=999)")

    # 2.4 处理制度文本 → 应命中我们刚注册的自定义策略
    _print_sub("2.4 处理制度文本 → 预期命中自定义策略 legal_hierarchy")
    r = service.chunk_text(POLICY_TEXT, file_path="信息安全管理制度.docx")
    _preview_chunks(r, preview=4)

    # 2.5 再处理 FAQ / 代码 / 报告
    for label, text, fp in [
        ("FAQ", FAQ_TEXT, "faq.md"),
        ("Python 代码", PYTHON_CODE, "core.py"),
        ("长报告", LONG_REPORT_TEXT, "report.md"),
    ]:
        _print_sub(f"2.6 处理 {label}")
        r = service.chunk_text(text, file_path=fp)
        _preview_chunks(r, preview=2)

    # 2.7 查看累计统计
    _print_sub("2.7 service.get_stats() 累计运行统计")
    stats = service.get_stats()
    print(
        f"    total_processed = {stats['total_processed']}\n"
        f"    avg_chunk_count = {stats['avg_chunk_count']:.2f}\n"
        f"    avg_latency_ms  = {stats['avg_latency_ms']:.2f}\n"
        f"    strategy_usage  = {json.dumps(stats['strategy_usage'], ensure_ascii=False)}\n"
        f"    classifier_stats= {stats['classifier_stats']}"
    )


def demo_3_chunk_file_and_parse() -> None:
    """Demo 3：chunk_file() 与 parse_file() —— 通过临时文件演示文件路径流"""

    _print_header("Demo 3：chunk_file() / parse_file() 从文件处理")

    # 创建临时目录 + 3 个临时文件，演示走"解析 → 分类 → 路由 → 分块"完整链路
    with tempfile.TemporaryDirectory() as tmpdir:
        files = {
            "policy.md": POLICY_TEXT,
            "faq.md": FAQ_TEXT,
            "utils.py": PYTHON_CODE,
        }
        paths = []
        for name, content in files.items():
            p = os.path.join(tmpdir, name)
            with open(p, "w", encoding="utf-8") as f:
                f.write(content)
            paths.append(p)

        from app.chunk import chunk_file, parse_file

        for p in paths:
            _print_sub(f"3.1 chunk_file({os.path.basename(p)!r})")
            r = chunk_file(p)
            _preview_chunks(r, preview=2)
            if r.get("parsed"):
                print(
                    f"    parsed.title={r['parsed'].get('title')!r}  "
                    f"table_count={r['parsed'].get('table_count')}  "
                    f"errors={r['parsed'].get('parsing_errors')}"
                )

        # parse_file：只解析，不分类不分块
        _print_sub("3.2 parse_file(policy.md) → 返回结构化元素列表")
        parsed = parse_file(paths[0])
        print(
            f"    title           = {parsed['title']!r}\n"
            f"    raw_text length = {len(parsed['raw_text'])}\n"
            f"    element count   = {len(parsed['elements'])}\n"
            f"    metadata        = {parsed['metadata']}\n"
            f"    table_count     = {parsed['table_count']}\n"
            f"    quality_score   = {parsed['quality_score']}\n"
            f"    parsing_errors  = {parsed['parsing_errors']}\n"
            f"    前 3 个元素类型  = {[e['type'] for e in parsed['elements'][:3]]}"
        )


def demo_4_advanced() -> None:
    """Demo 4：进阶场景 —— CSV 表格感知、正则日志、结果 JSON 序列化"""

    _print_header("Demo 4：进阶场景（表格 / 日志 / JSON 序列化）")

    CSV_TEXT = (
        "员工编号,姓名,部门,岗位,入职日期,办公城市,直属上级\n"
        "E001,张伟,技术中心,后端架构师,2020-03-15,北京,E010\n"
        "E002,李娜,产品中心,高级产品经理,2021-06-01,上海,E011\n"
        "E003,王强,技术中心,前端工程师,2019-11-20,深圳,E010\n"
        "E004,刘敏,人力资源部,HRBP,2022-02-14,北京,E012\n"
        "E005,陈杰,财务部,财务主管,2018-08-08,北京,E013\n"
        "E006,赵雪,市场部,品牌专员,2023-04-03,上海,E014\n"
    )

    LOG_TEXT = (
        "2025-08-25 09:00:01 INFO  [server] service started on port 8080\n"
        "2025-08-25 09:00:05 INFO  [auth]   user alice login success from 10.0.0.12\n"
        "2025-08-25 09:00:11 WARN  [cache]  redis timeout, fallback to local cache\n"
        "2025-08-25 09:00:23 INFO  [order]  create order O20250825-0001, user=alice\n"
        "2025-08-25 09:00:41 ERROR [pay]    payment failed for order O20250825-0001, reason=bank_decline\n"
        "2025-08-25 09:00:42 INFO  [order]  retry payment for order O20250825-0001 (1/3)\n"
        "2025-08-25 09:00:44 INFO  [pay]    payment success, order=O20250825-0001\n"
        "2025-08-25 09:01:00 INFO  [notify] send email: receipt.pdf to alice@example.com\n"
    )

    from app.chunk import chunk_text, list_strategies

    _print_sub("4.1 CSV 文本 + file_path=xx.csv → 预期 table_aware 策略")
    r = chunk_text(CSV_TEXT, file_path="employees.csv")
    _preview_chunks(r, preview=4)

    _print_sub("4.2 日志文本 + file_path=app.log → 预期 log_session (regex) 策略")
    r = chunk_text(LOG_TEXT, file_path="app.log")
    _preview_chunks(r, preview=4)

    _print_sub("4.3 结果可直接 JSON 序列化（chunk_file/chunk_text 返回值均为原生 dict/list/str）")
    r = chunk_text(FAQ_TEXT, file_path="faq.md",
                   metadata={"author": "张三", "version": "1.0.0"})
    serialized = json.dumps(r, ensure_ascii=False, indent=2)
    # 只截取前 600 字符做预览
    preview = serialized[:600] + ("\n  ... (已截断)" if len(serialized) > 600 else "")
    print("  JSON 预览：")
    print("\n".join("    " + line for line in preview.splitlines()))


# ======================================================================
# 入口
# ======================================================================
def main() -> None:
    print("\n" + "#" * 78)
    print("#  app.chunk 对外 API Demo")
    print("#" * 78)

    # 依次跑 4 个 Demo；失败的打印异常但不中断后续
    demos = [
        ("Demo 1：便捷函数", demo_1_quick_functions),
        ("Demo 2：ChunkService 实例", demo_2_service_instance),
        ("Demo 3：文件路径流", demo_3_chunk_file_and_parse),
        ("Demo 4：表格/日志/JSON", demo_4_advanced),
    ]
    for name, func in demos:
        try:
            func()
        except Exception as exc:  # noqa: BLE001
            print(f"\n  ❌ {name} 运行失败：{type(exc).__name__}: {exc}")
            import traceback
            traceback.print_exc()

    # 收尾：重置默认单例，避免影响其它进程内用例
    from app.chunk import reset_default_service
    reset_default_service()

    print("\n" + "#" * 78)
    print("#  Demo 执行完毕")
    print("#" * 78)


if __name__ == "__main__":
    main()
