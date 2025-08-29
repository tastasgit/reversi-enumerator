#!/usr/bin/env python3
"""
リバーシの局面列挙プログラム

FEN形式をコマンドラインまたはOBFファイルから受け取り、
n手先のありえる盤面を全てOBFファイル群（最小形式）および標準出力として出力する。
"""

import argparse
import sys
import os
from datetime import datetime
from typing import List, Tuple, Set


class ReversiBoard:
    """リバーシの盤面を表現するクラス"""
    
    def __init__(self, fen_str: str = None):
        """
        盤面を初期化する
        
        Args:
            fen_str: FEN形式の文字列（例：8/8/8/3OX3/3XO3/8/8/8 X）
        """
        if fen_str is None:
            # デフォルトの初期配置（FEN形式）
            fen_str = "8/8/8/3OX3/3XO3/8/8/8 X"
        
        self.board = [['-' for _ in range(8)] for _ in range(8)]
        self.current_player = 'X'  # X=黒, O=白
        self.parse_fen(fen_str)
    
    def parse_fen(self, fen_str: str):
        """FEN形式文字列をパースして盤面を設定"""
        parts = fen_str.strip().split()
        if not parts:
            raise ValueError("空のFEN文字列です")
        
        board_part = parts[0]
        rows = board_part.split('/')
        
        if len(rows) != 8:
            raise ValueError(f"FEN形式の行数が不正です（期待: 8、実際: {len(rows)}）")
        
        for row_idx, row_str in enumerate(rows):
            col_idx = 0
            for char in row_str:
                if char.isdigit():
                    # 数字は空きマスの数
                    empty_count = int(char)
                    for _ in range(empty_count):
                        if col_idx < 8:
                            self.board[row_idx][col_idx] = '-'
                            col_idx += 1
                elif char.upper() == 'X':
                    # X = 黒石
                    if col_idx < 8:
                        self.board[row_idx][col_idx] = 'X'
                        col_idx += 1
                elif char.upper() == 'O':
                    # O = 白石
                    if col_idx < 8:
                        self.board[row_idx][col_idx] = 'O'
                        col_idx += 1
                else:
                    raise ValueError(f"不正なFEN文字: {char}")
            
            if col_idx != 8:
                raise ValueError(f"行 {row_idx + 1} のマス数が不正です（期待: 8、実際: {col_idx}）")
        
        # 手番を読み取り
        if len(parts) >= 2:
            turn_char = parts[1].upper()
            if turn_char in ['X', 'B']:
                self.current_player = 'X'
            elif turn_char in ['O', 'W']:
                self.current_player = 'O'
            else:
                raise ValueError(f"不正な手番: {parts[1]}")
        else:
            # 手番が指定されていない場合は空きマス数で判定
            empty_count = sum(1 for row in self.board for cell in row if cell == '-')
            self.current_player = 'X' if empty_count % 2 == 0 else 'O'
    
    def to_fen(self) -> str:
        """盤面をFEN形式文字列に変換"""
        fen_rows = []
        for row in range(8):
            fen_row = ''
            empty_count = 0
            for col in range(8):
                cell = self.board[row][col]
                if cell == '-':
                    empty_count += 1
                else:
                    if empty_count > 0:
                        fen_row += str(empty_count)
                        empty_count = 0
                    fen_row += cell
            
            if empty_count > 0:
                fen_row += str(empty_count)
            
            fen_rows.append(fen_row)
        
        board_fen = '/'.join(fen_rows)
        return f"{board_fen} {self.current_player}"
    
    def to_obf_minimal(self) -> str:
        """OBF最小形式に変換（盤面文字列のみ）"""
        board_str = ''
        for row in range(8):
            for col in range(8):
                cell = self.board[row][col]
                if cell == 'X':
                    board_str += 'X'
                elif cell == 'O':
                    board_str += 'O'
                else:
                    board_str += '-'
        
        return f"{board_str} {self.current_player};"
    
    def to_edax_format(self) -> str:
        """edax setboard用の形式に変換"""
        board_str = ''
        for row in range(8):
            for col in range(8):
                cell = self.board[row][col]
                if cell == 'X':
                    board_str += 'x'
                elif cell == 'O':
                    board_str += 'o'
                else:
                    board_str += '-'
        
        turn_char = 'x' if self.current_player == 'X' else 'o'
        return f"{board_str} {turn_char}"
    
    def copy(self) -> 'ReversiBoard':
        """盤面のコピーを作成"""
        new_board = ReversiBoard()
        new_board.board = [row[:] for row in self.board]
        new_board.current_player = self.current_player
        return new_board
    
    def rotate_90(self) -> 'ReversiBoard':
        """盤面を時計回りに90度回転"""
        new_board = self.copy()
        for i in range(8):
            for j in range(8):
                new_board.board[j][7-i] = self.board[i][j]
        return new_board
    
    def flip_horizontal(self) -> 'ReversiBoard':
        """盤面を水平方向に反転"""
        new_board = self.copy()
        for i in range(8):
            for j in range(8):
                new_board.board[i][7-j] = self.board[i][j]
        return new_board
    
    def get_all_symmetries(self) -> List['ReversiBoard']:
        """盤面の8つの対称変換をすべて取得"""
        symmetries = []
        current = self
        
        # 回転: 0度, 90度, 180度, 270度
        for _ in range(4):
            symmetries.append(current.copy())
            current = current.rotate_90()
        
        # 水平反転してから回転: 0度, 90度, 180度, 270度
        current = self.flip_horizontal()
        for _ in range(4):
            symmetries.append(current.copy())
            current = current.rotate_90()
        
        return symmetries
    
    def normalize(self) -> str:
        """盤面を正規化してFEN文字列を返す（8つの対称変換の中で辞書順最小のもの）"""
        symmetries = self.get_all_symmetries()
        fen_strings = [board.to_fen() for board in symmetries]
        return min(fen_strings)
    
    def get_valid_moves(self) -> List[Tuple[int, int]]:
        """有効な手のリストを取得"""
        moves = []
        for row in range(8):
            for col in range(8):
                if self.is_valid_move(row, col):
                    moves.append((row, col))
        return moves
    
    def is_valid_move(self, row: int, col: int) -> bool:
        """指定位置が有効な手かどうか判定"""
        if self.board[row][col] != '-':
            return False
        
        # 8方向をチェック
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1),
                     (0, 1), (1, -1), (1, 0), (1, 1)]
        
        for dr, dc in directions:
            if self._can_flip_direction(row, col, dr, dc):
                return True
        
        return False
    
    def _can_flip_direction(self, row: int, col: int, dr: int, dc: int) -> bool:
        """指定方向に石を裏返せるかチェック"""
        r, c = row + dr, col + dc
        opponent = 'O' if self.current_player == 'X' else 'X'
        
        # 隣が相手の石でない場合は無効
        if not (0 <= r < 8 and 0 <= c < 8) or self.board[r][c] != opponent:
            return False
        
        # 相手の石が続く限り進む
        r += dr
        c += dc
        while 0 <= r < 8 and 0 <= c < 8 and self.board[r][c] == opponent:
            r += dr
            c += dc
        
        # 自分の石で終わる場合は有効
        return 0 <= r < 8 and 0 <= c < 8 and self.board[r][c] == self.current_player
    
    def make_move(self, row: int, col: int) -> 'ReversiBoard':
        """手を打って新しい盤面を返す"""
        if not self.is_valid_move(row, col):
            return None
        
        new_board = self.copy()
        new_board.board[row][col] = new_board.current_player
        
        # 8方向に裏返す
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1),
                     (0, 1), (1, -1), (1, 0), (1, 1)]
        
        for dr, dc in directions:
            new_board._flip_direction(row, col, dr, dc)
        
        # 手番を交代
        new_board.current_player = 'O' if new_board.current_player == 'X' else 'X'
        
        # 次のプレイヤーに有効な手がない場合はパス
        if not new_board.get_valid_moves():
            new_board.current_player = 'O' if new_board.current_player == 'X' else 'X'
            # 両者とも打てない場合はゲーム終了（そのまま返す）
        
        return new_board
    
    def _flip_direction(self, row: int, col: int, dr: int, dc: int):
        """指定方向の石を裏返す"""
        if not self._can_flip_direction(row, col, dr, dc):
            return
        
        r, c = row + dr, col + dc
        opponent = 'O' if self.current_player == 'X' else 'X'
        
        # 裏返す石のリストを作成
        to_flip = []
        while 0 <= r < 8 and 0 <= c < 8 and self.board[r][c] == opponent:
            to_flip.append((r, c))
            r += dr
            c += dc
        
        # 石を裏返す
        for fr, fc in to_flip:
            self.board[fr][fc] = self.current_player


def enumerate_positions(board: ReversiBoard, depth: int, unique_only: bool = True) -> Set[str]:
    """
    指定手数先の全ての可能な局面を列挙
    
    Args:
        board: 現在の盤面
        depth: 何手先の局面を列挙するか
        unique_only: Trueの場合、回転・反転で同一の局面は重複排除する
    
    Returns:
        FEN形式の局面文字列のセット
    """
    positions = set()
    
    def _enumerate_recursive(current_board: ReversiBoard, remaining_depth: int):
        # 指定深度に到達した場合のみ局面を追加
        if remaining_depth == 0:
            if unique_only:
                positions.add(current_board.normalize())
            else:
                positions.add(current_board.to_fen())
            return
        
        # 有効な手を取得
        moves = current_board.get_valid_moves()
        
        # 有効な手がない場合（パスまたはゲーム終了）
        if not moves:
            # 手番を交代してチェック
            test_board = current_board.copy()
            test_board.current_player = 'O' if test_board.current_player == 'X' else 'X'
            if test_board.get_valid_moves():
                # パスの場合、手番交代して再帰
                _enumerate_recursive(test_board, remaining_depth - 1)
            # 両者とも打てない場合はゲーム終了（何もしない）
            return
        
        # 各有効な手について再帰探索
        for row, col in moves:
            new_board = current_board.make_move(row, col)
            if new_board:
                _enumerate_recursive(new_board, remaining_depth - 1)
    
    _enumerate_recursive(board, depth)
    return positions


def read_positions_from_obf(obf_file: str) -> List[str]:
    """OBFファイルから局面を読み取り、FEN形式のリストを返す"""
    positions = []
    try:
        with open(obf_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line or line.startswith('%'):
                    continue
                
                # OBF形式をパース（最初のセミコロンまでが盤面部分）
                parts = line.split(';', 1)
                if not parts[0]:
                    continue
                
                board_part = parts[0].strip()
                try:
                    # OBF形式からFEN形式に変換
                    fen = convert_obf_to_fen(board_part)
                    positions.append(fen)
                except ValueError as e:
                    print(f"警告: OBFファイル {obf_file} の行 {line_num} をスキップしました: {e}", 
                          file=sys.stderr)
    except FileNotFoundError:
        print(f"エラー: OBFファイル '{obf_file}' が見つかりません", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"エラー: OBFファイル読み込み中にエラーが発生しました: {e}", file=sys.stderr)
        sys.exit(1)
    
    return positions


def convert_obf_to_fen(obf_str: str) -> str:
    """OBF形式の盤面文字列をFEN形式に変換"""
    parts = obf_str.strip().split()
    if not parts:
        raise ValueError("空のOBF文字列です")
    
    board_part = parts[0]
    if len(board_part) < 64:
        raise ValueError(f"OBF盤面文字列が短すぎます（{len(board_part)}文字）")
    
    # 最初の64文字を使用
    board_chars = board_part[:64]
    
    # 手番を取得（65文字目または次の部分から）
    turn_char = 'X'  # デフォルト
    if len(board_part) > 64:
        turn_char = board_part[64].upper()
    elif len(parts) > 1:
        turn_char = parts[1].upper()
    
    # OBF文字をFEN用に変換
    fen_chars = []
    for char in board_chars:
        if char.upper() in ['B', 'X', '*']:
            fen_chars.append('X')
        elif char.upper() in ['O', 'W']:
            fen_chars.append('O')
        else:
            fen_chars.append('-')
    
    # FEN形式に変換
    fen_rows = []
    for row in range(8):
        row_str = ''.join(fen_chars[row*8:(row+1)*8])
        fen_row = ''
        empty_count = 0
        
        for char in row_str:
            if char == '-':
                empty_count += 1
            else:
                if empty_count > 0:
                    fen_row += str(empty_count)
                    empty_count = 0
                fen_row += char
        
        if empty_count > 0:
            fen_row += str(empty_count)
        
        fen_rows.append(fen_row)
    
    # 手番を正規化
    if turn_char in ['B', 'X', '*']:
        turn_char = 'X'
    elif turn_char in ['O', 'W']:
        turn_char = 'O'
    else:
        turn_char = 'X'  # デフォルト
    
    return '/'.join(fen_rows) + f' {turn_char}'


def write_obf_files(positions: Set[str], base_output_dir: str = '.', subdir_name: str = None):
    """各局面をOBF最小形式でファイルに出力"""
    if subdir_name is None:
        # サブディレクトリ名が指定されていない場合はタイムスタンプを使用
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        subdir_name = f"positions_{timestamp}"
    
    # 出力ディレクトリを作成
    output_dir = os.path.join(base_output_dir, subdir_name)
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    for i, fen in enumerate(sorted(positions), 1):
        try:
            board = ReversiBoard(fen)
            obf_content = board.to_obf_minimal()
            
            filename = f"position_{i:06d}.obf"
            filepath = os.path.join(output_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(obf_content + '\n')
                
        except Exception as e:
            print(f"警告: 局面 {i} のOBFファイル作成に失敗しました: {e}", file=sys.stderr)


def main():
    """メイン関数"""
    parser = argparse.ArgumentParser(
        description='リバーシの局面列挙プログラム - FEN/OBF形式からn手先の全局面を生成',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  # 標準初期盤面から2手先まで列挙（簡単）
  python reversi_enumerator.py -n 2
  
  # コマンドラインでFEN形式を指定
  python reversi_enumerator.py --fen "8/8/8/3OX3/3XO3/8/8/8 X" -n 2
  
  # コマンドラインでOBF形式を指定
  python reversi_enumerator.py --obf "----------------------------OX------XO--------------------------- X" -n 2
  
  # OBFファイルから局面を読み込み
  python reversi_enumerator.py --obf-file positions.obf -n 1
  
  # OBFファイル出力を無効にして標準出力のみ
  python reversi_enumerator.py --fen "8/8/8/3OX3/3XO3/8/8/8 X" -n 2 --no-obf-output
  
  # edax setboard形式で出力
  python reversi_enumerator.py --fen "8/8/8/3OX3/3XO3/8/8/8 X" -n 1 --edax-format
        """
    )
    
    input_group = parser.add_mutually_exclusive_group(required=False)
    input_group.add_argument(
        '--fen',
        help='FEN形式の初期局面（例: "8/8/8/3OX3/3XO3/8/8/8 X"）（省略時は標準初期盤面）'
    )
    input_group.add_argument(
        '--obf',
        help='OBF形式の初期局面（例: "----------------------------OX------XO--------------------------- X"）'
    )
    input_group.add_argument(
        '--obf-file',
        help='局面を記載したOBFファイル'
    )
    
    parser.add_argument(
        '-n', '--depth',
        type=int,
        default=1,
        help='何手先まで列挙するか（デフォルト: 1）'
    )
    parser.add_argument(
        '--output-dir',
        default='.',
        help='OBFファイル出力ディレクトリ（デフォルト: カレントディレクトリ）'
    )
    parser.add_argument(
        '--no-obf-output',
        action='store_true',
        help='OBFファイル出力を無効にする'
    )
    parser.add_argument(
        '--edax-format',
        action='store_true',
        help='標準出力をedax setboard形式で出力する'
    )
    parser.add_argument(
        '--allow-duplicates',
        action='store_true',
        help='回転・反転による同一局面の重複を許可する'
    )
    parser.add_argument(
        '--subdir-name',
        help='OBFファイルを格納するサブディレクトリ名（省略時は"positions_YYYYMMDD_HHMMSS"で自動生成）'
    )
    
    args = parser.parse_args()
    
    if args.depth < 0:
        print("エラー: 深度は0以上である必要があります", file=sys.stderr)
        sys.exit(1)
    
    # 入力局面を取得
    initial_positions = []
    
    if args.fen:
        initial_positions = [args.fen]
    elif args.obf:
        # OBF形式をFEN形式に変換
        try:
            fen = convert_obf_to_fen(args.obf)
            initial_positions = [fen]
        except ValueError as e:
            print(f"エラー: OBF形式の解析に失敗しました: {e}", file=sys.stderr)
            sys.exit(1)
    elif args.obf_file:
        initial_positions = read_positions_from_obf(args.obf_file)
    else:
        # 初期局面が指定されなかった場合、標準初期盤面を使用
        initial_positions = ["8/8/8/3OX3/3XO3/8/8/8 X"]
    
    if not initial_positions:
        print("エラー: 有効な初期局面が見つかりませんでした", file=sys.stderr)
        sys.exit(1)
    
    # 全局面を列挙
    all_positions = set()
    
    for fen in initial_positions:
        try:
            board = ReversiBoard(fen)
            positions = enumerate_positions(board, args.depth, unique_only=not args.allow_duplicates)
            all_positions.update(positions)
        except ValueError as e:
            print(f"警告: 局面 '{fen}' をスキップしました: {e}", file=sys.stderr)
    
    if not all_positions:
        print("エラー: 列挙できる局面がありませんでした", file=sys.stderr)
        sys.exit(1)
    
    # 標準出力に出力（FEN形式またはedax形式、1行あたり1盤面）
    for fen in sorted(all_positions):
        if args.edax_format:
            board = ReversiBoard(fen)
            print(board.to_edax_format())
        else:
            print(fen)
    
    # OBFファイル出力
    if not args.no_obf_output:
        write_obf_files(all_positions, args.output_dir, args.subdir_name)
        # 出力先ディレクトリを表示用に取得
        if args.subdir_name:
            actual_output_dir = os.path.join(args.output_dir, args.subdir_name)
        else:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            actual_output_dir = os.path.join(args.output_dir, f"positions_{timestamp}")
        print(f"# {len(all_positions)} 局面をOBFファイルとして {actual_output_dir} に出力しました",
              file=sys.stderr)


if __name__ == '__main__':
    main()