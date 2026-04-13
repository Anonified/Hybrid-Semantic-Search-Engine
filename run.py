
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def main():
    parser = argparse.ArgumentParser(description="Semantic Search Engine — Web UI")
    parser.add_argument("--host",   default="127.0.0.1", help="Bind host")
    parser.add_argument("--port",   default=8000, type=int, help="Bind port")
    parser.add_argument("--reload", action="store_true",   help="Enable hot-reload (dev)")
    args = parser.parse_args()

    try:
        import uvicorn
    except ImportError:
        print("uvicorn not installed. Run: pip install uvicorn")
        sys.exit(1)

    print(f"\n🔍  Semantic Search Engine")
    print(f"    Web UI → http://{args.host}:{args.port}")
    print(f"    API    → http://{args.host}:{args.port}/docs\n")

    uvicorn.run(
        "api.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()
