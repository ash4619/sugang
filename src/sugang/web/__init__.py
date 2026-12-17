"""웹 버전 실행: uv run sugang-web → http://127.0.0.1:8000"""

from __future__ import annotations

import argparse


def main(argv: list[str] | None = None) -> None:
    import uvicorn

    parser = argparse.ArgumentParser(prog="sugang-web", description="수강계획 도우미 웹 서버")
    parser.add_argument("--host", default="127.0.0.1", help="외부 접속을 허용하려면 0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true", help="코드 수정 시 자동 재시작 (개발용)")
    args = parser.parse_args(argv)
    print(f"수강계획 도우미: http://{args.host}:{args.port}")
    uvicorn.run("sugang.web.app:app", host=args.host, port=args.port, reload=args.reload)
