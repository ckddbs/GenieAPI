#!/usr/bin/env python3
"""Search songs on Genie Music from the command line."""

import argparse
import json
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="지니뮤직에서 노래를 검색합니다.",
    )
    parser.add_argument(
        "query",
        help="검색어. 예: Ditto, 아이유 좋은날",
    )
    parser.add_argument(
        "-l",
        "--limit",
        type=int,
        default=10,
        help="가져올 검색 결과 개수 (기본값: 10)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="검색 결과를 JSON 형식으로 출력합니다.",
    )
    parser.add_argument(
        "--lyrics-lines",
        type=int,
        default=3,
        help="각 검색 결과에 표시할 가사 첫 줄 개수. 0이면 표시하지 않습니다. (기본값: 3)",
    )
    return parser


def get_lyrics_preview(api, song_id: str, line_count: int) -> list[str]:
    if line_count < 1:
        return []

    lyrics = api.get_lyrics(song_id)
    return [line for line in lyrics.to_lrc().splitlines() if line.strip()][:line_count]


def get_lyrics_text(api, song_id: str) -> str:
    return api.get_lyrics(song_id).to_lrc()


def print_table(api, songs, lyrics_lines: int) -> None:
    if not songs:
        print("검색 결과가 없습니다.")
        return

    for index, song in enumerate(songs, start=1):
        print(f"{index}. {song.title} - {song.artist}")
        print(f"   URL: {song.url}")
        if lyrics_lines > 0:
            try:
                preview_lines = get_lyrics_preview(api, song.id, lyrics_lines)
            except Exception as error:
                print(f"   가사 미리보기: 조회 실패 ({error})")
            else:
                print("   가사 미리보기:")
                if preview_lines:
                    for line in preview_lines:
                        print(f"     {line}")
                else:
                    print("     지니 가사 없음")


def print_selected_lyrics(api, songs) -> None:
    if not songs:
        return

    try:
        selected = input("\n전체 가사를 볼 번호를 입력하세요. 건너뛰려면 Enter: ").strip()
    except EOFError:
        return

    if not selected:
        return

    try:
        selected_index = int(selected)
    except ValueError:
        print("번호를 숫자로 입력하세요.", file=sys.stderr)
        return

    if selected_index < 1 or selected_index > len(songs):
        print(f"1부터 {len(songs)} 사이의 번호를 입력하세요.", file=sys.stderr)
        return

    song = songs[selected_index - 1]
    try:
        lyrics_text = get_lyrics_text(api, song.id)
    except Exception as error:
        print(f"전체 가사 조회 실패: {error}", file=sys.stderr)
        return

    print(f"\n[{selected_index}] {song.title} - {song.artist}")
    print(song.url)
    print()
    if lyrics_text:
        print(lyrics_text)
    else:
        print("지니 가사 없음")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit 값은 1 이상이어야 합니다.")
    if args.lyrics_lines < 0:
        parser.error("--lyrics-lines 값은 0 이상이어야 합니다.")

    try:
        from genieapi import GenieAPI
        from genieapi.Error import GenieScraperError
    except ModuleNotFoundError as error:
        missing_module = error.name or str(error)
        print(
            f"필수 모듈이 없습니다: {missing_module}\n"
            "README.md 안내대로 먼저 설치하세요: pip install requests beautifulsoup4",
            file=sys.stderr,
        )
        return 1

    try:
        api = GenieAPI()
        songs = api.search_song(args.query, limit=args.limit)
    except GenieScraperError as error:
        print(f"검색 실패: {error}", file=sys.stderr)
        return 1

    if args.json:
        results = []
        for song in songs:
            song_data = {
                "title": f"{song.title} - {song.artist}",
                "url": song.url,
            }
            if args.lyrics_lines > 0:
                try:
                    song_data["lyrics_preview"] = get_lyrics_preview(
                        api,
                        song.id,
                        args.lyrics_lines,
                    )
                    if not song_data["lyrics_preview"]:
                        song_data["lyrics_preview_status"] = "not_found"
                except GenieScraperError as error:
                    song_data["lyrics_preview_error"] = str(error)
            results.append(song_data)
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print_table(api, songs, args.lyrics_lines)
        print_selected_lyrics(api, songs)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
