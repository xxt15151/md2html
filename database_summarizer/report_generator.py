# report_generator.py
from typing import Dict, List, Any
from datetime import datetime
import json
from tabulate import tabulate
import textwrap

class ReportGenerator:
    """数据库报告生成器"""
    
    def __init__(self, summary: Dict[str, Any]):
        self.summary = summary
        self.report_lines = []
    
    def generate_text_report(self, output_file: str = None) -> str:
        """生成文本格式报告"""
        self.report_lines = []
        
        # 报告头部
        self._add_header()
        
        # 数据库概览
        self._add_database_overview()
        
        # 数据质量摘要
        self._add_data_quality_summary()
        
        # 表级详情
        self._add_tables_detail()
        
        # 关系分析
        self._add_relationships()
        
        # 建议和问题
        self._add_recommendations()
        
        # 报告尾部
        self._add_footer()
        
        # 生成完整报告
        report = '\n'.join(self.report_lines)
        
        # 保存到文件
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"报告已保存到: {output_file}")
        
        return report
    
    def _add_header(self):
        """添加报告头部"""
        self.report_lines.append("=" * 80)
        self.report_lines.append("                    数据库摘要报告")
        self.report_lines.append("=" * 80)
        self.report_lines.append("")
        
        timestamp = self.summary.get('database_overview', {}).get('analysis_timestamp', 
                     datetime.now().isoformat())
        self.report_lines.append(f"生成时间: {timestamp}")
        self.report_lines.append("")
    
    def _add_database_overview(self):
        """添加数据库概览"""
        overview = self.summary.get('database_overview', {})
        
        self.report_lines.append("一、数据库概览")
        self.report_lines.append("-" * 40)
        self.report_lines.append("")
        
        table_data = [
            ["数据库类型", overview.get('database_type', '未知')],
            ["总表数", overview.get('total_tables', 0)],
            ["分析表数", overview.get('tables_analyzed', 0)],
            ["采样限制", f"{overview.get('sample_limit_per_table', 0):,} 行/表"],
            ["分析耗时", f"{self.summary.get('analysis_duration', 0):.2f} 秒"]
        ]
        
        self.report_lines.append(tabulate(table_data, tablefmt="grid"))
        self.report_lines.append("")
    
    def _add_data_quality_summary(self):
        """添加数据质量摘要"""
        quality = self.summary.get('data_quality', {})
        
        self.report_lines.append("二、数据质量摘要")
        self.report_lines.append("-" * 40)
        self.report_lines.append("")
        
        table_data = [
            ["总行数", f"{quality.get('total_rows', 0):,}"],
            ["总列数", quality.get('total_columns', 0)],
            ["存在问题列数", quality.get('columns_with_issues', 0)]
        ]
        
        self.report_lines.append(tabulate(table_data, tablefmt="grid"))
        self.report_lines.append("")
        
        # 详细问题
        issues = quality.get('issue_details', [])
        if issues:
            self.report_lines.append("数据质量问题详情:")
            for issue in issues[:10]:  # 最多显示10个
                self.report_lines.append(f"  - {issue['table']}.{issue['column']}: {', '.join(issue['issues'])}")
            
            if len(issues) > 10:
                self.report_lines.append(f"  ... 还有 {len(issues) - 10} 个问题未显示")
            
            self.report_lines.append("")
    
    def _add_tables_detail(self):
        """添加表级详情"""
        tables = self.summary.get('tables', {})
        
        self.report_lines.append("三、表级分析详情")
        self.report_lines.append("=" * 80)
        
        for table_name, table_info in tables.items():
            self._add_single_table_detail(table_name, table_info)
    
    def _add_single_table_detail(self, table_name: str, table_info: Dict[str, Any]):
        """添加单个表的详情"""
        self.report_lines.append("")
        self.report_lines.append(f"表名: {table_name}")
        self.report_lines.append("-" * 40)
        
        # 表基本信息
        table_summary = [
            ["行数", f"{table_info.get('row_count', 0):,}"],
            ["采样行数", table_info.get('sample_size', 0)],
            ["列数", table_info.get('columns_count', 0)],
            ["主键", ', '.join(table_info.get('primary_keys', [])) or '无']
        ]
        
        self.report_lines.append(tabulate(table_summary, tablefmt="simple"))
        self.report_lines.append("")
        
        # 列分析
        columns_analysis = table_info.get('columns_analysis', {})
        if not columns_analysis:
            self.report_lines.append("  无列数据")
            return
        
        for col_name, col_info in columns_analysis.items():
            self._add_column_detail(col_name, col_info)
        
        # 外键信息
        foreign_keys = table_info.get('foreign_keys', [])
        if foreign_keys:
            self.report_lines.append("  外键约束:")
            for fk in foreign_keys:
                self.report_lines.append(f"    - {fk['constrained_columns'][0]} -> {fk['referred_table']}.{fk['referred_columns'][0]}")
            self.report_lines.append("")
        
        # 索引信息
        indexes = table_info.get('indexes', [])
        if indexes:
            self.report_lines.append("  索引:")
            for idx in indexes:
                cols = ', '.join(idx.get('column_names', []))
                unique = "唯一" if idx.get('unique') else "非唯一"
                self.report_lines.append(f"    - {idx.get('name', '未命名')}: {cols} ({unique})")
            self.report_lines.append("")
        
        # 数据预览
        preview = table_info.get('sample_data_preview', [])
        if preview and len(preview) > 0:
            self.report_lines.append("  数据预览 (前5行):")
            preview_lines = json.dumps(preview, ensure_ascii=False, indent=2)
            # 格式化预览
            for line in preview_lines.split('\n'):
                if len(line) > 100:
                    self.report_lines.append(textwrap.fill(line, width=100, subsequent_indent='      '))
                else:
                    self.report_lines.append(f"    {line}")
            self.report_lines.append("")
    
    def _add_column_detail(self, col_name: str, col_info: Dict[str, Any]):
        """添加列详情"""
        sql_type = col_info.get('sql_type', '未知')
        is_primary = "主键" if col_info.get('is_primary') else ""
        nullable = "不可为空" if not col_info.get('is_nullable') else "可为空"
        
        analysis = col_info.get('analysis', {})
        data_type = analysis.get('data_type', 'unknown')
        
        # 列标题
        col_header = f"  {col_name} ({sql_type})"
        if is_primary:
            col_header += f" [{is_primary}]"
        col_header += f" - {nullable}"
        self.report_lines.append(col_header)
        
        # 数据类型说明
        type_descriptions = {
            'numeric': '数值型',
            'string': '字符串型',
            'datetime': '日期时间型',
            'boolean': '布尔型',
            'categorical': '分类数据',
            'unknown': '未知类型'
        }
        self.report_lines.append(f"    类型: {type_descriptions.get(data_type, data_type)}")
        
        # 基本统计
        if 'non_null_count' in analysis:
            null_count = analysis.get('null_count', 0)
            null_percent = analysis.get('null_percentage', 0)
            self.report_lines.append(f"    非空值: {analysis['non_null_count']:,} | 空值: {null_count} ({null_percent}%)")
        
        # 根据数据类型显示不同统计
        if data_type == 'numeric':
            stats = []
            if 'min' in analysis and 'max' in analysis:
                stats.append(f"范围: {analysis['min']} ~ {analysis['max']}")
            if 'mean' in analysis:
                stats.append(f"均值: {analysis['mean']:.2f}")
            if 'median' in analysis:
                stats.append(f"中位数: {analysis['median']:.2f}")
            if 'std' in analysis:
                stats.append(f"标准差: {analysis['std']:.2f}")
            if stats:
                self.report_lines.append(f"    统计: {' | '.join(stats)}")
            
            if 'outlier_percentage' in analysis and analysis['outlier_percentage'] > 0:
                self.report_lines.append(f"    异常值: {analysis['outlier_percentage']}% ({analysis.get('outlier_count', 0)}个)")
        
        elif data_type == 'string':
            if 'unique_count' in analysis:
                unique_pct = analysis.get('cardinality_percentage', 0)
                self.report_lines.append(f"    唯一值: {analysis['unique_count']} ({unique_pct}%)")
            
            if 'min_length' in analysis and 'max_length' in analysis:
                self.report_lines.append(f"    长度: {analysis['min_length']}~{analysis['max_length']} 字符")
            
            if 'top_values' in analysis:
                top_vals = analysis['top_values']
                if top_vals['values']:
                    top_val = top_vals['values'][0]
                    top_pct = top_vals['percentages'][0]
                    self.report_lines.append(f"    最常见值: '{top_val}' ({top_pct}%)")
        
        elif data_type == 'datetime':
            if 'min_date' in analysis and 'max_date' in analysis:
                time_span = analysis.get('time_span_human', '')
                self.report_lines.append(f"    时间范围: {analysis['min_date']} 到 {analysis['max_date']}")
                if time_span:
                    self.report_lines.append(f"    时间跨度: {time_span}")
        
        elif data_type == 'boolean':
            if 'true_percentage' in analysis:
                self.report_lines.append(f"    True: {analysis.get('true_count', 0)} ({analysis['true_percentage']}%)")
            if 'false_percentage' in analysis:
                self.report_lines.append(f"    False: {analysis.get('false_count', 0)} ({analysis['false_percentage']}%)")
        
        elif data_type == 'categorical':
            if 'unique_categories' in analysis:
                self.report_lines.append(f"    类别数: {analysis['unique_categories']}")
            if 'most_common_category' in analysis:
                self.report_lines.append(f"    最常见类别: '{analysis['most_common_category']}' ({analysis.get('most_common_percentage', 0)}%)")
        
        self.report_lines.append("")  # 空行分隔
    
    def _add_relationships(self):
        """添加关系分析"""
        relationships = self.summary.get('relationships', {})
        foreign_keys = relationships.get('foreign_keys', [])
        
        if foreign_keys:
            self.report_lines.append("四、表关系分析")
            self.report_lines.append("-" * 40)
            self.report_lines.append("")
            
            self.report_lines.append("外键关系:")
            for fk in foreign_keys:
                self.report_lines.append(f"  {fk['from_table']}.{fk['from_column']} → {fk['to_table']}.{fk['to_column']}")
            
            self.report_lines.append("")
    
    def _add_recommendations(self):
        """添加建议"""
        self.report_lines.append("五、建议与优化")
        self.report_lines.append("-" * 40)
        self.report_lines.append("")
        
        recommendations = []
        
        # 分析数据质量问题
        quality = self.summary.get('data_quality', {})
        issues = quality.get('issue_details', [])
        
        high_null_cols = [i for i in issues if i.get('null_percentage', 0) > 50]
        if high_null_cols:
            rec = f"发现 {len(high_null_cols)} 个列的缺失率超过50%，建议检查数据完整性或考虑删除这些列"
            recommendations.append(rec)
        
        # 分析索引
        tables = self.summary.get('tables', {})
        tables_without_pk = []
        
        for table_name, table_info in tables.items():
            pk = table_info.get('primary_keys', [])
            if not pk:
                tables_without_pk.append(table_name)
        
        if tables_without_pk:
            rec = f"以下表没有主键: {', '.join(tables_without_pk)}，建议添加主键以提高查询性能"
            recommendations.append(rec)
        
        # 添加通用建议
        recommendations.extend([
            "1. 对于高基数列（唯一值多的列），考虑建立索引以提高查询性能",
            "2. 对于频繁查询的列组合，考虑建立复合索引",
            "3. 定期清理和维护数据库，删除不必要的旧数据",
            "4. 对于大表，考虑分区或分表以提高查询效率",
            "5. 重要的业务表应建立完整的外键约束以确保数据一致性"
        ])
        
        for i, rec in enumerate(recommendations, 1):
            self.report_lines.append(f"{i}. {rec}")
        
        self.report_lines.append("")
    
    def _add_footer(self):
        """添加报告尾部"""
        self.report_lines.append("=" * 80)
        self.report_lines.append("报告生成完成")
        self.report_lines.append("=" * 80)
    
    def generate_json_report(self, output_file: str = None) -> str:
        """生成JSON格式报告"""
        report = {
            'summary': self.summary,
            'generated_at': datetime.now().isoformat(),
            'report_type': 'database_summary'
        }
        
        json_str = json.dumps(report, ensure_ascii=False, indent=2, default=str)
        
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(json_str)
        
        return json_str