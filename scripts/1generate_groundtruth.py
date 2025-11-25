#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSV坐标转换为UTM坐标系并可视化

Usage:
    python3 1generate_groundtruth.py /home/hyz/05_LYK/camera_calibration_data/camera_calibration_evaluation/data/ground_truth/20251124131451.csv
"""

import sys
import os
import argparse
import pandas as pd
import matplotlib.pyplot as plt
from pyproj import Transformer
import re

# 获取项目根目录 (脚本所在目录的上一级)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)


def parse_dms_to_decimal(dms_str):
    """
    将度分秒格式转换为十进制度数
    例如: "31°11′48.1667″" -> 31.196713
    """
    if pd.isna(dms_str) or dms_str == '':
        return None
    
    # 清理字符串中的特殊字符
    dms_str = str(dms_str).strip()
    
    # 匹配度分秒格式: XX°YY′ZZ.ZZZZ″
    pattern = r'(\d+)[°\xa1\xe3](\d+)[′\xa1\xe4](\d+\.?\d*)[″\xa1\xe5]?'
    match = re.search(pattern, dms_str)
    
    if match:
        degrees = float(match.group(1))
        minutes = float(match.group(2))
        seconds = float(match.group(3))
        
        # 转换为十进制度数
        decimal = degrees + minutes/60 + seconds/3600
        return decimal
    
    return None


def resolve_path(path):
    """
    解析路径，支持相对于项目根目录或当前目录的路径
    """
    if os.path.isabs(path):
        return path
    
    # 先尝试相对于当前工作目录
    cwd_path = os.path.join(os.getcwd(), path)
    if os.path.exists(cwd_path):
        return os.path.abspath(cwd_path)
    
    # 再尝试相对于项目根目录
    root_path = os.path.join(PROJECT_ROOT, path)
    if os.path.exists(root_path):
        return os.path.abspath(root_path)
    
    # 都不存在，返回相对于当前目录的绝对路径
    return os.path.abspath(cwd_path)


def convert_to_utm(csv_file):
    """
    读取CSV文件，将经纬度坐标转换为UTM坐标系
    """
    # 读取CSV文件，使用GBK编码
    try:
        df = pd.read_csv(csv_file, encoding='gbk')
    except:
        try:
            df = pd.read_csv(csv_file, encoding='gb18030')
        except:
            df = pd.read_csv(csv_file, encoding='utf-8')
    
    print(f"Read {len(df)} coordinate points")
    print(f"Columns: {df.columns.tolist()}")
    
    # 查找经纬度列
    lat_col = None
    lon_col = None
    
    for col in df.columns:
        if '纬度' in col or 'lat' in col.lower():
            if '原始' in col:
                lat_col = col
        if '经度' in col or 'lon' in col.lower():
            if '原始' in col:
                lon_col = col
    
    if lat_col is None or lon_col is None:
        print("Error: Latitude/Longitude columns not found")
        print("Available columns:", df.columns.tolist())
        return None
    
    print(f"Using columns: Latitude={lat_col}, Longitude={lon_col}")
    
    # 解析经纬度
    lats = []
    lons = []
    valid_indices = []
    
    for idx, row in df.iterrows():
        lat = parse_dms_to_decimal(row[lat_col])
        lon = parse_dms_to_decimal(row[lon_col])
        
        if lat is not None and lon is not None:
            lats.append(lat)
            lons.append(lon)
            valid_indices.append(idx)
    
    print(f"Successfully parsed {len(lats)} coordinate points")
    
    if len(lats) == 0:
        print("Error: No valid coordinate data")
        return None
    
    # 确定UTM区域 (上海地区大约在UTM 51N)
    # 经度121度对应UTM 51N区
    utm_zone = int((lons[0] + 180) / 6) + 1
    hemisphere = 'north' if lats[0] >= 0 else 'south'
    
    print(f"UTM Zone: {utm_zone}{hemisphere[0].upper()}")
    
    # 创建坐标转换器 (WGS84 -> UTM)
    transformer = Transformer.from_crs(
        "EPSG:4326",  # WGS84
        f"EPSG:326{utm_zone}" if hemisphere == 'north' else f"EPSG:327{utm_zone}",  # UTM
        always_xy=True
    )
    
    # 转换坐标
    utm_x = []
    utm_y = []
    
    for lat, lon in zip(lats, lons):
        x, y = transformer.transform(lon, lat)
        utm_x.append(x)
        utm_y.append(y)
    
    # 创建结果DataFrame
    result_df = df.iloc[valid_indices].copy()
    result_df['UTM_X'] = utm_x
    result_df['UTM_Y'] = utm_y
    result_df['纬度_十进制'] = lats
    result_df['经度_十进制'] = lons
    
    return result_df


def visualize_coordinates(df, output_file='coordinate_plot.png'):
    """
    可视化UTM坐标分布
    """
    plt.figure(figsize=(8, 8))
    
    utm_x = df['UTM_X'].values
    utm_y = df['UTM_Y'].values
    
    # 绘制UTM坐标分布
    plt.scatter(utm_x, utm_y, c='blue', s=100, alpha=0.6, edgecolors='black')
    plt.xlabel('UTM Easting (m)', fontsize=12)
    plt.ylabel('UTM Northing (m)', fontsize=12)
    plt.title('UTM Coordinates Distribution', fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3)
    plt.axis('equal')
    
    # 标注点号
    for idx, row in df.iterrows():
        if '点名' in df.columns:
            label = row['点名']
        else:
            label = f"P{idx+1}"
        plt.annotate(label, (row['UTM_X'], row['UTM_Y']), 
                    xytext=(5, 5), textcoords='offset points', fontsize=8)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\nVisualization saved to: {output_file}")
    
    try:
        plt.show()
    except:
        print("Cannot display plot window (running in headless environment)")


def main():
    parser = argparse.ArgumentParser(
        description='CSV坐标转换为UTM坐标系并可视化',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python3 1generate_groundtruth.py data/ground_truth/20251124131451.csv"""
    )
    
    parser.add_argument('csv_file', help='输入的CSV文件路径 (支持相对路径或绝对路径)')
    parser.add_argument('-o', '--output', default='intermediate', 
                        help='输出目录 (默认: intermediate/)')
    
    args = parser.parse_args()
    
    # 解析输入文件路径
    csv_file = resolve_path(args.csv_file)
    
    if not os.path.exists(csv_file):
        print(f"Error: File not found: {csv_file}")
        print(f"Tried paths:")
        print(f"  - {os.path.join(os.getcwd(), args.csv_file)}")
        print(f"  - {os.path.join(PROJECT_ROOT, args.csv_file)}")
        sys.exit(1)
    
    # 确定输出目录
    output_dir = resolve_path(args.output)
    # 如果输出路径不存在，创建它
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    print(f"Processing file: {csv_file}")
    print(f"Output directory: {output_dir}")
    print("=" * 60)
    
    # 转换坐标
    result_df = convert_to_utm(csv_file)
    
    if result_df is None:
        sys.exit(1)
    
    # 生成输出文件名
    base_name = os.path.basename(csv_file).replace('.csv', '')
    output_csv = os.path.join(output_dir, f'1groundtruth_utm.csv')
    result_df.to_csv(output_csv, index=False, encoding='utf-8-sig')
    print(f"\nUTM coordinates saved to: {output_csv}")
    
    # 打印前几行
    if '点名' in result_df.columns:
        print(result_df[['点名', 'UTM_X', 'UTM_Y', '纬度_十进制', '经度_十进制']].head())
    else:
        print(result_df[['UTM_X', 'UTM_Y', '纬度_十进制', '经度_十进制']].head())
    
    # 可视化
    output_plot = os.path.join(output_dir, f'1groundtruth_utm.png')
    visualize_coordinates(result_df, output_plot)
    
    print("\nProcessing completed!")


if __name__ == "__main__":
    main()