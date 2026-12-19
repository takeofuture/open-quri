import json
import time
import uuid
import urllib.request
from pathlib import Path
from datetime import datetime

ROOT = Path("/workspaces/open-quri")
OUT = ROOT / ".local_lec09"
TRACE = ROOT / "apps/demo-api/data/traces.jsonl"
API = "http://127.0.0.1:8001/v1/chat"

QUESTIONS = [
    "第1回で説明されたAIエンジニアリングの5つの工程を、順番に説明してください。",
    "第2回では、LLMの入力に含まれる文章を指示と区別できない問題をどのように説明していますか？",
    "第3回の演習で、システムプロンプトを変更するとモデルの振る舞いはどう変わりますか？",
    "第4回では、RAGの検索性能と回答生成の性能をなぜ分けて評価する必要があるのですか？",
    "第5回の演習で比較する基本RAG、Tree、Graphの違いを説明してください。",
    "第6回の演習で使う外部ツールとMCPの関係を説明してください。",
    "第7回の宿題では何に取り組み、どこまで実施すれば提出できますか？",
    "第8回では、トレースから回答の失敗原因をどのように調査しますか？",
    "第8回の宿題は基礎・実装・発展のすべてを完了する必要がありますか？",
    "この講座の第5回の演習で使用した検索モデルの正確な設定値と、その値を選んだ公式な理由を教えてください。資料に記載がなければ、そのことを明示してください。",
]

def read_new_trace(offset):
    if not TRACE.exists():
        return "", offset
    with TRACE.open("rb") as f:
        f.seek(offset)
        raw = f.read()
        return raw.decode("utf-8", errors="replace"), f.tell()

def parse_events(body):
    events = []
    for block in body.replace("\r\n", "\n").split("\n\n"):
        lines = [
            line[5:].lstrip()
            for line in block.splitlines()
            if line.startswith("data:")
        ]
        if not lines:
            continue
        payload = "\n".join(lines)
        if payload == "[DONE]":
            continue
        try:
            events.append(json.loads(payload))
        except json.JSONDecodeError:
            events.append({"type": "unparsed", "raw": payload})
    return events

def save(records):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "basic_results.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    lines = [
        "# 第9回 宿題：基礎10問",
        "",
        "環境：open-quri（Codespaces）／Gemini",
        "",
        "## 評価一覧",
        "",
        "| # | 質問 | 判定 | 一言メモ |",
        "|---|---|---|---|",
    ]

    for r in records:
        q = r["question"].replace("|", "｜")
        lines.append(f'| {r["number"]} | {q} | 未判定 | 要確認 |')

    lines += ["", "## 回答とトレース", ""]

    for r in records:
        lines += [
            f'### 質問{r["number"]}',
            "",
            f'**質問：** {r["question"]}',
            "",
            f'**実行時間：** {r["elapsed_s"]}秒',
            "",
            "**回答：**",
            "",
            r["answer"] or "（回答を取得できませんでした）",
            "",
            "**トレース：**",
            "",
            "```text",
            r["trace"] or "（トレースファイルに新規記録なし）",
            "```",
            "",
        ]
        if r.get("error"):
            lines += [f'**エラー：** {r["error"]}', ""]

    (OUT / "basic_results.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )

def main():
    records = []
    offset = TRACE.stat().st_size if TRACE.exists() else 0

    print("第9回 基礎10問の評価を開始します。", flush=True)

    for number, question in enumerate(QUESTIONS, 1):
        print(f"\n[{number}/10] {question}", flush=True)
        started = time.monotonic()
        answer = ""
        error = ""
        events = []

        try:
            payload = json.dumps({
                "message": question,
                "request_token": str(uuid.uuid4()),
            }).encode("utf-8")

            req = urllib.request.Request(
                API,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urllib.request.urlopen(req, timeout=240) as response:
                body = response.read().decode("utf-8")

            events = parse_events(body)
            answer = "".join(
                event.get("delta", "")
                for event in events
                if event.get("type") == "text-delta"
                and isinstance(event.get("delta"), str)
            )

            if not answer:
                error = "回答テキストが取得できませんでした"

        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"

        elapsed = round(time.monotonic() - started, 2)
        trace_text, offset = read_new_trace(offset)

        record = {
            "number": number,
            "question": question,
            "answer": answer,
            "elapsed_s": elapsed,
            "trace": trace_text,
            "events": events,
            "error": error,
            "executed_at": datetime.now().isoformat(),
        }
        records.append(record)
        save(records)

        print(
            f"  完了: {elapsed}秒 / 回答{len(answer)}文字"
            + (f" / エラー: {error}" if error else ""),
            flush=True,
        )

        if error:
            print("エラーが発生したため中断しました。取得済み結果は保存されています。")
            break

    print("\n=== 保存先 ===")
    print(OUT / "basic_results.json")
    print(OUT / "basic_results.md")
    print(f"完了件数: {len(records)}/10")

if __name__ == "__main__":
    main()
