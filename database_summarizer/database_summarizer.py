# database_summarizer.py
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd
from datetime import datetime
import json
from collections import defaultdict
import numpy as np
from tqdm import tqdm
import logging

from db_connector import DatabaseConnector
from data_analyzers import ColumnAnalyzer

logger = logging.getLogger(__name__)

class DatabaseSummarizer:
    """数据库摘要器 - 核心类"""
    
    def __init__(self, connection_string: str, sample_limit: int = 10000):
        """
        初始化数据库摘要器
        
        Args:
            connection_string: 数据库连接字符串
            sample_limit: 每个表采样行数限制
        """
        self.connector = DatabaseConnector(connection_string, sample_limit)
        self.summary = {}
        self.analysis_time = None
        self.sample_limit = sample_limit
        
    def analyze_database(self, specific_tables: List[str] = None) -> Dict[str, Any]:
        """
        分析整个数据库
        
        Args:
            specific_tables: 指定要分析的表（None表示分析所有表）
        """
        logger.info("开始分析数据库...")
        start_time = datetime.now()
        
        # 获取所有表
        all_tables = self.connector.get_all_tables()
        
        if specific_tables:
            tables_to_analyze = [t for t in specific_tables if t in all_tables]
            if len(tables_to_analyze) != len(specific_tables):
                missing = set(specific_tables) - set(all_tables)
                logger.warning(f"以下表不存在: {missing}")
        else:
            tables_to_analyze = all_tables
        
        logger.info(f"将分析 {len(tables_to_analyze)} 个表")
        
        # 数据库总体信息
        database_summary = {
            'database_type': self._get_database_type(),
            'total_tables': len(all_tables),
            'tables_analyzed': len(tables_to_analyze),
            'analysis_timestamp': datetime.now().isoformat(),
            'sample_limit_per_table': self.sample_limit,
        }
        
        # 分析每个表
        tables_summary = {}
        for table_name in tqdm(tables_to_analyze, desc="分析表"):
            try:
                table_summary = self._analyze_table(table_name)
                tables_summary[table_name] = table_summary
                logger.info(f"表 '{table_name}' 分析完成: {table_summary['row_count']} 行, {table_summary['columns_count']} 列")
            except Exception as e:
                logger.error(f"分析表 '{table_name}' 失败: {e}")
                tables_summary[table_name] = {'error': str(e), 'table_name': table_name}
        
        # 跨表关系分析
        relationships = self._analyze_relationships(tables_to_analyze)
        
        # 数据质量分析
        data_quality = self._analyze_data_quality(tables_summary)
        
        # 构建完整摘要
        self.summary = {
            'database_overview': database_summary,
            'tables': tables_summary,
            'relationships': relationships,
            'data_quality': data_quality,
            'analysis_duration': (datetime.now() - start_time).total_seconds()
        }
        
        self.analysis_time = datetime.now()
        logger.info(f"数据库分析完成，耗时 {self.summary['analysis_duration']:.2f} 秒")
        
        return self.summary
    
    def _analyze_table(self, table_name: str) -> Dict[str, Any]:
        """分析单个表"""
        try:
            # 获取表结构
            schema = self.connector.get_table_schema(table_name)
            
            # 获取样本数据
            sample_data = self.connector.get_table_data_sample(table_name)
            
            # 分析每个列
            columns_analysis = {}
            
            # 安全地获取columns，处理可能的异常
            columns_list = []
            try:
                columns_list = schema.get('columns', [])
                if not isinstance(columns_list, list):
                    columns_list = []
            except Exception as e:
                logger.warning(f"获取表 {table_name} 的列信息失败: {e}")
                columns_list = []
            
            for column_info in columns_list:
                try:
                    # 安全获取列名
                    column_name = None
                    if isinstance(column_info, dict):
                        column_name = column_info.get('name', '')
                    elif hasattr(column_info, 'name'):
                        column_name = column_info.name
                    else:
                        continue
                    
                    if not column_name:
                        continue
                    
                    column_type = ''
                    if isinstance(column_info, dict):
                        column_type = column_info.get('type', '')
                    elif hasattr(column_info, 'type'):
                        column_type = str(column_info.type)
                    
                    # 如果列在样本数据中
                    if column_name in sample_data.columns:
                        series = sample_data[column_name]
                        column_analysis = ColumnAnalyzer.analyze_column(series, column_name, str(column_type))
                        columns_analysis[column_name] = {
                            'sql_type': str(column_type),
                            'analysis': column_analysis,
                            'is_primary': column_name in schema.get('primary_keys', []),
                            'is_nullable': column_info.get('nullable', True) if isinstance(column_info, dict) else True
                        }
                    else:
                        # 列不在样本数据中（可能是空表）
                        columns_analysis[column_name] = {
                            'sql_type': str(column_type),
                            'analysis': {'data_type': 'unknown', 'no_data': True},
                            'is_primary': column_name in schema.get('primary_keys', []),
                            'is_nullable': column_info.get('nullable', True) if isinstance(column_info, dict) else True
                        }
                        
                except Exception as e:
                    logger.warning(f"分析列 {column_name if 'column_name' in locals() else 'unknown'} 失败: {e}")
                    continue
            
            # 如果从schema中没获取到列，尝试从样本数据中获取
            if not columns_analysis and not sample_data.empty:
                for column_name in sample_data.columns:
                    series = sample_data[column_name]
                    column_analysis = ColumnAnalyzer.analyze_column(series, column_name, 'unknown')
                    columns_analysis[column_name] = {
                        'sql_type': 'unknown',
                        'analysis': column_analysis,
                        'is_primary': False,
                        'is_nullable': True
                    }
            
            # 表级统计
            table_stats = {
                'row_count': schema.get('row_count', 0),
                'sample_size': len(sample_data),
                'columns_count': len(columns_analysis) or len(sample_data.columns) if not sample_data.empty else 0,
                'primary_keys': schema.get('primary_keys', []),
                'foreign_keys': schema.get('foreign_keys', []),
                'indexes': schema.get('indexes', []),
                'columns_analysis': columns_analysis,
            }
            
            # 只在有数据时添加预览
            if not sample_data.empty:
                table_stats['sample_data_preview'] = self._get_sample_preview(sample_data)
            
            return table_stats
            
        except Exception as e:
            logger.error(f"分析表 '{table_name}' 失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            
            # 返回错误信息
            return {
                'table_name': table_name,
                'error': str(e),
                'row_count': 0,
                'sample_size': 0,
                'columns_count': 0,
                'primary_keys': [],
                'foreign_keys': [],
                'indexes': [],
                'columns_analysis': {}
            }
    
    def _analyze_relationships(self, tables: List[str]) -> Dict[str, Any]:
        """分析表之间的关系"""
        relationships = {
            'foreign_keys': [],
            'potential_relationships': []
        }
        
        for table in tables:
            try:
                schema = self.connector.get_table_schema(table)
                for fk in schema.get('foreign_keys', []):
                    relationships['foreign_keys'].append({
                        'from_table': table,
                        'from_column': fk['constrained_columns'][0] if fk.get('constrained_columns') else '',
                        'to_table': fk.get('referred_table', ''),
                        'to_column': fk['referred_columns'][0] if fk.get('referred_columns') else '',
                        'name': fk.get('name', '')
                    })
            except Exception as e:
                logger.warning(f"获取表 {table} 外键失败: {e}")
        
        return relationships
    
    def _analyze_data_quality(self, tables_summary: Dict) -> Dict[str, Any]:
        """分析数据质量"""
        total_columns = 0
        total_rows = 0
        columns_with_issues = []
        
        for table_name, table_info in tables_summary.items():
            if 'error' in table_info:
                continue
                
            total_rows += table_info.get('row_count', 0)
            
            columns_analysis = table_info.get('columns_analysis', {})
            for col_name, col_info in columns_analysis.items():
                total_columns += 1
                
                analysis = col_info.get('analysis', {})
                null_percentage = analysis.get('null_percentage', 0)
                
                # 检查数据质量问题
                issues = []
                
                if null_percentage > 50:
                    issues.append(f"高缺失率 ({null_percentage}%)")
                
                if 'data_type' in analysis and analysis['data_type'] == 'numeric':
                    if 'outlier_percentage' in analysis and analysis['outlier_percentage'] > 10:
                        issues.append(f"高异常值比例 ({analysis['outlier_percentage']}%)")
                
                if issues:
                    columns_with_issues.append({
                        'table': table_name,
                        'column': col_name,
                        'issues': issues,
                        'null_percentage': null_percentage
                    })
        
        return {
            'total_tables': len(tables_summary),
            'total_columns': total_columns,
            'total_rows': total_rows,
            'columns_with_issues': len(columns_with_issues),
            'issue_details': columns_with_issues
        }
    
    def _get_sample_preview(self, df: pd.DataFrame, max_rows: int = 5, max_cols: int = 10) -> List[Dict]:
        """获取样本数据预览"""
        if df.empty:
            return []
        
        # 限制行列数
        preview_df = df.head(max_rows)
        if len(df.columns) > max_cols:
            preview_df = preview_df.iloc[:, :max_cols]
        
        # 转换为字典列表
        preview = preview_df.to_dict('records')
        
        # 处理特殊类型（如numpy类型）
        processed_preview = []
        for row in preview:
            processed_row = {}
            for key, value in row.items():
                if pd.isna(value):
                    processed_row[key] = None
                elif isinstance(value, (np.integer, np.floating)):
                    processed_row[key] = float(value)
                elif isinstance(value, np.ndarray):
                    processed_row[key] = value.tolist()
                elif isinstance(value, pd.Timestamp):
                    processed_row[key] = value.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    processed_row[key] = str(value)[:100]  # 截断长字符串
            processed_preview.append(processed_row)
        
        return processed_preview
    
    def _get_database_type(self) -> str:
        """获取数据库类型"""
        conn_string = self.connector.connection_string.lower()
        if 'sqlite' in conn_string:
            return 'SQLite'
        elif 'mysql' in conn_string:
            return 'MySQL'
        elif 'postgresql' in conn_string or 'postgres' in conn_string:
            return 'PostgreSQL'
        else:
            return 'Unknown'
    
    def get_summary(self) -> Dict[str, Any]:
        """获取分析摘要"""
        return self.summary
    
    def close(self):
        """关闭连接"""
        self.connector.close()