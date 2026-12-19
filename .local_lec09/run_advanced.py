import json
import sys
import time
import uuid
import urllib.request
from datetime import datetime
from pathlib import Path

import run_basic as basic

OUT = Path("/workspaces/open-quri/.local_lec09")
MODE = sys.argv[1] if len(sys.argv) > 1 else "before"
assert MODE in ("before", "after", "advanced")

RESULT = OUT / f"implementation_{MODE}.json"
REPORT = OUT / f"implementation_{MODE}.md"

EXTRA_QUESTIONS = [
    "第1回でAIエンジニアリングを5つの工程に分ける理由を説明してください。",
    "第2回で説明されたハルシネーションへの対処方法を挙げてください。",
    "第3回ではツール呼び出しと通常のテキスト生成をどう区別しますか？",
    "第4回のRAG評価でrecall@kは何を測りますか？",
    "第5回で長い資料を全文投入する方法にはどのような問題がありますか？",
    "第6回ではMCPサーバーにツールを追加するとき、何を変更しますか？",
    "第7回の宿題は基礎・実装・発展のどれか1つで完了できますか？",
    "第8回ではシステムプロンプトの変更による品質低下をどう検出しますか？",
    "第8回の演習でMLflowのrunを比較すると何が分かりますか？",
    "第9回の宿題で基礎・実装・発展のうち実装に必要な評価件数と改善内容を教えてください。",
]

QUESTIONS = basic.QUESTIONS + EXTRA_QUESTIONS

def save(records):
    RESULT.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    lines = [
        f"# 第9回 実装：変更{MODE}の20問評価",
        "",
        "## 評価一覧",
        "",
        "| # | 質問 | 判定 | 根拠 | 時間（秒） |",
        "|---|---|---|---|---:|",
    ]

    for r in records:
        q = r["question"].replace("|", "｜")
        status = "要判定" if not r["error"] else "実行エラー"
        lines.append(
            f'| {r["number"]} | {q} | {status} | 要確認 | {r["elapsed_s"]} |'
        )

    lines += ["", "## 回答・トレース", ""]

    for r in records:
        lines += [
            f'### 質問{r["number"]}',
            "",
            f'**質問：** {r["question"]}',
            "",
            f'**回答：**',
            "",
            r["answer"] or "（回答なし）",
            "",
            f'**実行時間：** {r["elapsed_s"]}秒',
            f'**試行回数：** {r["attempts"]}',
            f'**エラー：** {r["error"] or "なし"}',
            "",
            "**トレース：**",
            "",
            "```json",
            json.dumps(r["trace"], ensure_ascii=False, indent=2),
            "```",
            "",
        ]

    REPORT.write_text("\n".join(lines), encoding="utf-8")

def run_question(number, question):
    attempts = []
    for attempt in range(1, 4):
        started = time.monotonic()
        answer = ""
        error = ""
        events = []
        offset = basic.TRACE.stat().st_size if basic.TRACE.exists() else 0

        try:
            body = json.dumps({
                "message": question,
                "request_token": str(uuid.uuid4()),
            }).encode("utf-8")

            req = urllib.request.Request(
                basic.API,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urllib.request.urlopen(req, timeout=240) as response:
                events = basic.parse_events(
                    response.read().decode("utf-8")
                )

            answer = "".join(
                e.get("delta", "")
                for e in events
                if e.get("type") == "text-delta"
                and isinstance(e.get("delta"), str)
            )

            errors = [e for e in events if e.get("type") == "error"]
            if errors:
                error = json.dumps(errors, ensure_ascii=False)
            elif not answer:
                error = "回答0文字"

        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"

        elapsed = round(time.monotonic() - started, 2)
        raw, _ = basic.read_new_trace(offset)

        traces = []
        for line in raw.splitlines():
            try:
                traces.append(json.loads(line))
            except json.JSONDecodeError:
                pass

        matching = [
            t for t in traces if t.get("question") == question
        ]

        attempts.append({
            "attempt": attempt,
            "elapsed_s": elapsed,
            "error": error,
        })

        print(
            f"  試行{attempt}: {elapsed}秒 / {len(answer)}字"
            + (f" / {error[:100]}" if error else ""),
            flush=True,
        )

        if not error:
            break

        if attempt < 3:
            time.sleep(3)

    return {
        "number": number,
        "question": question,
        "answer": answer,
        "elapsed_s": elapsed,
        "attempts": attempt,
        "attempt_history": attempts,
        "trace": matching[-1] if matching else None,
        "error": error,
        "executed_at": datetime.now().isoformat(),
    }

def main():
    if RESULT.exists():
        records = json.loads(RESULT.read_text(encoding="utf-8"))
    else:
        records = []

    success = {
        r["number"]: r
        for r in records
        if r.get("answer") and not r.get("error")
    }
    print(f"実装評価：{MODE} / 成功済み {len(success)}/20", flush=True)

    for number, question in enumerate(QUESTIONS, 1):
        if number in success:
            print(f"[{number}/20] スキップ（保存済み）", flush=True)
            continue

        print(f"\n[{number}/20] {question}", flush=True)
        record = run_question(number, question)

        records = [
            r for r in records if r["number"] != number
        ]
        records.append(record)
        records.sort(key=lambda r: r["number"])
        save(records)

    completed = sum(
        bool(r.get("answer")) and not r.get("error")
        for r in records
    )
    print(f"\n成功：{completed}/20")
    print("JSON:", RESULT)
    print("Markdown:", REPORT)

if __name__ == "__main__":
    main()
