# data_analyzers.py
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Tuple, Optional
from scipy import stats
import warnings
from datetime import datetime
import json
from collections import Counter
import math

warnings.filterwarnings('ignore')

class ColumnAnalyzer:
    """列数据分析器"""
    
    @staticmethod
    def analyze_numeric_column(series: pd.Series, column_name: str) -> Dict[str, Any]:
        """分析数值型列"""
        if series.empty or not pd.api.types.is_numeric_dtype(series):
            return {}
        
        # 过滤NaN值
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return {}
        
        # 基本统计
        stats_dict = {
            'data_type': 'numeric',
            'non_null_count': int(clean_series.count()),
            'null_count': int(series.isnull().sum()),
            'null_percentage': round(series.isnull().mean() * 100, 2),
            'min': float(clean_series.min()),
            'max': float(clean_series.max()),
            'mean': float(clean_series.mean()),
            'median': float(clean_series.median()),
            'std': float(clean_series.std()),
            'variance': float(clean_series.var()),
            'q1': float(clean_series.quantile(0.25)),
            'q3': float(clean_series.quantile(0.75)),
            'iqr': float(clean_series.quantile(0.75) - clean_series.quantile(0.25)),
        }
        
        # 偏度和峰度
        if len(clean_series) > 3:
            try:
                stats_dict['skewness'] = float(clean_series.skew())
                stats_dict['kurtosis'] = float(clean_series.kurtosis())
            except:
                pass
        
        # 众数
        try:
            mode_result = clean_series.mode()
            if not mode_result.empty:
                stats_dict['mode'] = float(mode_result.iloc[0])
                stats_dict['mode_count'] = int((clean_series == mode_result.iloc[0]).sum())
        except:
            pass
        
        # 数据分布
        if len(clean_series) > 1:
            try:
                # 检查是否为整数序列
                if clean_series.apply(lambda x: x == int(x)).all():
                    stats_dict['is_integer'] = True
                    # 统计唯一值数量
                    unique_values = len(clean_series.unique())
                    stats_dict['unique_count'] = unique_values
                    stats_dict['cardinality_percentage'] = round(unique_values / len(clean_series) * 100, 2)
            except:
                stats_dict['is_integer'] = False
        
        # 异常值检测
        if 'q1' in stats_dict and 'q3' in stats_dict:
            iqr = stats_dict['iqr']
            lower_bound = stats_dict['q1'] - 1.5 * iqr
            upper_bound = stats_dict['q3'] + 1.5 * iqr
            
            outliers = clean_series[(clean_series < lower_bound) | (clean_series > upper_bound)]
            if not outliers.empty:
                stats_dict['outlier_count'] = int(len(outliers))
                stats_dict['outlier_percentage'] = round(len(outliers) / len(clean_series) * 100, 2)
                stats_dict['outlier_min'] = float(outliers.min())
                stats_dict['outlier_max'] = float(outliers.max())
        
        return stats_dict
    
    @staticmethod
    def analyze_string_column(series: pd.Series, column_name: str) -> Dict[str, Any]:
        """分析字符串型列"""
        if series.empty or not (pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series)):
            return {}
        
        # 转换为字符串并处理NaN
        str_series = series.astype(str)
        clean_series = str_series.replace(['nan', 'NaN', 'None', 'null', 'NULL', ''], np.nan).dropna()
        
        if len(clean_series) == 0:
            return {}
        
        # 基本统计
        stats_dict = {
            'data_type': 'string',
            'non_null_count': int(clean_series.count()),
            'null_count': int(str_series.isnull().sum()),
            'null_percentage': round(str_series.isnull().mean() * 100, 2),
            'unique_count': int(clean_series.nunique()),
            'cardinality_percentage': round(clean_series.nunique() / len(clean_series) * 100, 2),
        }
        
        # 字符串长度分析
        lengths = clean_series.str.len()
        if len(lengths) > 0:
            stats_dict['min_length'] = int(lengths.min())
            stats_dict['max_length'] = int(lengths.max())
            stats_dict['avg_length'] = round(float(lengths.mean()), 2)
            stats_dict['std_length'] = round(float(lengths.std()), 2)
        
        # 值频率分析
        value_counts = clean_series.value_counts()
        if not value_counts.empty:
            top_values = value_counts.head(10)
            stats_dict['top_values'] = {
                'values': top_values.index.tolist(),
                'counts': top_values.values.tolist(),
                'percentages': (top_values.values / len(clean_series) * 100).round(2).tolist()
            }
        
        # 空白字符分析
        empty_count = (clean_series.str.strip() == '').sum()
        if empty_count > 0:
            stats_dict['empty_string_count'] = int(empty_count)
            stats_dict['empty_string_percentage'] = round(empty_count / len(clean_series) * 100, 2)
        
        # 模式检测
        if len(clean_series) > 0:
            # 检测是否为ID类型
            if clean_series.str.match(r'^[A-Za-z0-9_\-]+$').all():
                stats_dict['pattern'] = 'alphanumeric_id'
            
            # 检测是否为邮箱
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            email_count = clean_series.str.match(email_pattern, na=False).sum()
            if email_count > 0:
                stats_dict['email_count'] = int(email_count)
                stats_dict['email_percentage'] = round(email_count / len(clean_series) * 100, 2)
        
        return stats_dict
    
    @staticmethod
    def analyze_datetime_column(series: pd.Series, column_name: str) -> Dict[str, Any]:
        """分析日期时间型列"""
        if series.empty:
            return {}
        
        # 尝试转换为datetime
        try:
            datetime_series = pd.to_datetime(series, errors='coerce')
        except:
            return {}
        
        clean_series = datetime_series.dropna()
        if len(clean_series) == 0:
            return {}
        
        # 基本统计
        stats_dict = {
            'data_type': 'datetime',
            'non_null_count': int(clean_series.count()),
            'null_count': int(datetime_series.isnull().sum()),
            'null_percentage': round(datetime_series.isnull().mean() * 100, 2),
            'min_date': clean_series.min().strftime('%Y-%m-%d %H:%M:%S'),
            'max_date': clean_series.max().strftime('%Y-%m-%d %H:%M:%S'),
        }
        
        # 时间跨度
        time_span = clean_series.max() - clean_series.min()
        stats_dict['time_span_days'] = time_span.days
        stats_dict['time_span_seconds'] = time_span.total_seconds()
        
        if time_span.days > 0:
            stats_dict['time_span_human'] = f"{time_span.days} 天"
        
        # 日期分布分析
        if len(clean_series) > 1:
            # 按年、月、日统计
            stats_dict['year_range'] = f"{clean_series.dt.year.min()} - {clean_series.dt.year.max()}"
            
            # 最常见的年份
            year_counts = clean_series.dt.year.value_counts()
            if not year_counts.empty:
                stats_dict['most_common_year'] = int(year_counts.index[0])
                stats_dict['most_common_year_count'] = int(year_counts.iloc[0])
            
            # 最常见的月份
            month_counts = clean_series.dt.month.value_counts()
            if not month_counts.empty:
                month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                             'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
                stats_dict['most_common_month'] = month_names[month_counts.index[0] - 1]
                stats_dict['most_common_month_count'] = int(month_counts.iloc[0])
        
        return stats_dict
    
    @staticmethod
    def analyze_boolean_column(series: pd.Series, column_name: str) -> Dict[str, Any]:
        """分析布尔型列"""
        if series.empty:
            return {}
        
        # 尝试识别布尔值
        bool_series = pd.Series()
        try:
            if pd.api.types.is_bool_dtype(series):
                bool_series = series
            else:
                # 尝试转换常见的布尔表示
                bool_map = {
                    'true': True, 'false': False,
                    'True': True, 'False': False,
                    'TRUE': True, 'FALSE': False,
                    '1': True, '0': False,
                    'yes': True, 'no': False,
                    'Yes': True, 'No': False,
                    'YES': True, 'NO': False,
                    't': True, 'f': False,
                    'T': True, 'F': False
                }
                bool_series = series.map(bool_map)
        except:
            return {}
        
        clean_series = bool_series.dropna()
        if len(clean_series) == 0:
            return {}
        
        # 基本统计
        value_counts = clean_series.value_counts()
        
        stats_dict = {
            'data_type': 'boolean',
            'non_null_count': int(clean_series.count()),
            'null_count': int(bool_series.isnull().sum()),
            'null_percentage': round(bool_series.isnull().mean() * 100, 2),
        }
        
        # 布尔值统计
        if True in value_counts:
            stats_dict['true_count'] = int(value_counts[True])
            stats_dict['true_percentage'] = round(value_counts[True] / len(clean_series) * 100, 2)
        
        if False in value_counts:
            stats_dict['false_count'] = int(value_counts[False])
            stats_dict['false_percentage'] = round(value_counts[False] / len(clean_series) * 100, 2)
        
        return stats_dict
    
    @staticmethod
    def analyze_categorical_column(series: pd.Series, column_name: str) -> Dict[str, Any]:
        """分析分类数据列"""
        if series.empty:
            return {}
        
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return {}
        
        # 判断是否为分类数据（有限的不同值）
        unique_count = clean_series.nunique()
        total_count = len(clean_series)
        cardinality = unique_count / total_count
        
        if cardinality > 0.5:  # 超过50%的唯一值，可能不是分类数据
            return {}
        
        stats_dict = {
            'data_type': 'categorical',
            'non_null_count': int(clean_series.count()),
            'null_count': int(series.isnull().sum()),
            'null_percentage': round(series.isnull().mean() * 100, 2),
            'unique_categories': int(unique_count),
            'cardinality_percentage': round(cardinality * 100, 2),
        }
        
        # 类别频率
        value_counts = clean_series.value_counts()
        if not value_counts.empty:
            stats_dict['category_distribution'] = {
                'categories': value_counts.index.tolist()[:20],  # 最多显示20个类别
                'counts': value_counts.values.tolist()[:20],
                'percentages': (value_counts.values / total_count * 100).round(2).tolist()[:20]
            }
            
            # 最常见的类别
            stats_dict['most_common_category'] = str(value_counts.index[0])
            stats_dict['most_common_count'] = int(value_counts.iloc[0])
            stats_dict['most_common_percentage'] = round(value_counts.iloc[0] / total_count * 100, 2)
            
            # 最不常见的类别
            stats_dict['least_common_category'] = str(value_counts.index[-1])
            stats_dict['least_common_count'] = int(value_counts.iloc[-1])
            stats_dict['least_common_percentage'] = round(value_counts.iloc[-1] / total_count * 100, 2)
        
        return stats_dict
    
    @classmethod
    def analyze_column(cls, series: pd.Series, column_name: str, column_type: str = None) -> Dict[str, Any]:
        """
        智能分析列数据
        
        Args:
            series: 数据序列
            column_name: 列名
            column_type: SQL列类型（可选）
        """
        if series.empty:
            return {'data_type': 'unknown', 'empty': True}
        
        # 首先尝试根据SQL类型判断
        if column_type:
            column_type_lower = column_type.lower()
            
            # 数值类型
            if any(t in column_type_lower for t in ['int', 'decimal', 'float', 'double', 'number', 'numeric']):
                return cls.analyze_numeric_column(series, column_name)
            
            # 日期时间类型
            elif any(t in column_type_lower for t in ['date', 'time', 'datetime', 'timestamp']):
                return cls.analyze_datetime_column(series, column_name)
            
            # 布尔类型
            elif any(t in column_type_lower for t in ['bool', 'bit']):
                return cls.analyze_boolean_column(series, column_name)
        
        # 如果没有指定类型或类型不明确，自动检测
        result = {}
        
        # 尝试按顺序分析
        analyzers = [
            ('numeric', cls.analyze_numeric_column),
            ('datetime', cls.analyze_datetime_column),
            ('boolean', cls.analyze_boolean_column),
            ('categorical', cls.analyze_categorical_column),
            ('string', cls.analyze_string_column),
        ]
        
        for data_type, analyzer_func in analyzers:
            try:
                result = analyzer_func(series, column_name)
                if result:  # 如果分析成功
                    break
            except Exception as e:
                continue
        
        # 如果所有分析都失败
        if not result:
            result = {
                'data_type': 'unknown',
                'non_null_count': int(series.count()),
                'null_count': int(series.isnull().sum()),
                'null_percentage': round(series.isnull().mean() * 100, 2),
                'unique_count': int(series.nunique()),
                'sample_values': series.head(5).tolist()
            }
        
        return result