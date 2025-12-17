#!/usr/bin/env python3
"""
从 AMC 文件中提取手臂关节角度数据并保存到 CSV 文件。
提取的关节包括：lhumerus, lradius, rhumerus, rradius
角度值会自动从度转换为弧度。
"""

import csv
import re
import argparse
import math
from pathlib import Path


def parse_amc_file(amc_path: str) -> list[dict]:
    """
    解析 AMC 文件，提取手臂关节数据。
    
    Args:
        amc_path: AMC 文件路径
        
    Returns:
        包含每帧关节数据的字典列表
    """
    # 需要提取的关节名称
    target_joints = ['lhumerus', 'lradius', 'rhumerus', 'rradius']
    
    # 存储所有帧的数据
    frames_data = []
    
    with open(amc_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    current_frame = None
    current_frame_data = {}
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # 跳过头部注释和配置行
        if line.startswith('#') or line.startswith(':'):
            continue
        
        parts = line.split()
        if not parts:
            continue
        
        # 检查是否是帧号（纯数字）
        if parts[0].isdigit() and len(parts) == 1:
            # 保存上一帧的数据
            if current_frame is not None and current_frame_data:
                frames_data.append(current_frame_data)
            
            # 开始新帧
            current_frame = int(parts[0])
            current_frame_data = {'frame': current_frame}
            continue
        
        # 解析关节数据
        joint_name = parts[0]
        if joint_name in target_joints:
            # 将角度值转换为弧度
            values = [math.radians(float(v)) for v in parts[1:]]
            
            if joint_name == 'lhumerus':
                # lhumerus 有 3 个角度值
                current_frame_data['lhumerus_x'] = values[0] if len(values) > 0 else 0
                current_frame_data['lhumerus_y'] = values[1] if len(values) > 1 else 0
                current_frame_data['lhumerus_z'] = values[2] if len(values) > 2 else 0
            elif joint_name == 'lradius':
                # lradius 有 1 个角度值
                current_frame_data['lradius'] = values[0] if len(values) > 0 else 0
            elif joint_name == 'rhumerus':
                # rhumerus 有 3 个角度值
                current_frame_data['rhumerus_x'] = values[0] if len(values) > 0 else 0
                # shoulder_pitch_r_link 需要取反
                current_frame_data['rhumerus_y'] = -values[1] if len(values) > 1 else 0
                current_frame_data['rhumerus_z'] = values[2] if len(values) > 2 else 0
            elif joint_name == 'rradius':
                # rradius 有 1 个角度值
                current_frame_data['rradius'] = values[0] if len(values) > 0 else 0
    
    # 保存最后一帧
    if current_frame is not None and current_frame_data:
        frames_data.append(current_frame_data)
    
    return frames_data


def save_to_csv(data: list[dict], output_path: str):
    """
    将关节数据保存到 CSV 文件。
    
    Args:
        data: 关节数据列表
        output_path: 输出 CSV 文件路径
    """
    if not data:
        print("没有数据可保存！")
        return
    
    # CSV 列名
    fieldnames = [
        'frame',
        'lhumerus_x', 'lhumerus_y', 'lhumerus_z',
        'lradius',
        'rhumerus_x', 'rhumerus_y', 'rhumerus_z',
        'rradius'
    ]
    
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    
    print(f"数据已保存到: {output_path}")
    print(f"共提取 {len(data)} 帧数据")
    print("注意：角度值已从度转换为弧度")


def main():
    parser = argparse.ArgumentParser(
        description='从 AMC 文件提取手臂关节角度数据'
    )
    parser.add_argument(
        'input_file',
        type=str,
        help='输入的 AMC 文件路径'
    )
    parser.add_argument(
        '-o', '--output',
        type=str,
        default=None,
        help='输出的 CSV 文件路径（默认与输入文件同名，扩展名改为 .csv）'
    )
    
    args = parser.parse_args()
    
    input_path = Path(args.input_file)
    
    if not input_path.exists():
        print(f"错误：文件不存在 - {input_path}")
        return
    
    # 确定输出路径
    if args.output:
        output_path = args.output
    else:
        output_path = input_path.with_suffix('.csv')
    
    print(f"正在解析 AMC 文件: {input_path}")
    
    # 解析 AMC 文件
    data = parse_amc_file(str(input_path))
    
    # 保存到 CSV
    save_to_csv(data, str(output_path))
    
    # 打印数据预览
    if data:
        print("\n数据预览（前5帧）：")
        print("-" * 100)
        print(f"{'Frame':>6} | {'lhumerus_x':>10} {'lhumerus_y':>10} {'lhumerus_z':>10} | {'lradius':>8} | {'rhumerus_x':>10} {'rhumerus_y':>10} {'rhumerus_z':>10} | {'rradius':>8}")
        print("-" * 100)
        for frame_data in data[:5]:
            print(f"{frame_data.get('frame', 0):>6} | "
                  f"{frame_data.get('lhumerus_x', 0):>10.4f} "
                  f"{frame_data.get('lhumerus_y', 0):>10.4f} "
                  f"{frame_data.get('lhumerus_z', 0):>10.4f} | "
                  f"{frame_data.get('lradius', 0):>8.4f} | "
                  f"{frame_data.get('rhumerus_x', 0):>10.4f} "
                  f"{frame_data.get('rhumerus_y', 0):>10.4f} "
                  f"{frame_data.get('rhumerus_z', 0):>10.4f} | "
                  f"{frame_data.get('rradius', 0):>8.4f}")


if __name__ == '__main__':
    main()
