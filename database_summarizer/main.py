import argparse
import sys
from pathlib import Path
import logging

from database_summarizer import DatabaseSummarizer
from report_generator import ReportGenerator
from utils import create_sample_database

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('database_summarizer.log')
    ]
)
logger = logging.getLogger(__name__)

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='数据库摘要者 - 自动分析数据库并生成统计报告')
    parser.add_argument('--db', type=str, help='数据库连接字符串 (如: sqlite:///mydb.db)')
    parser.add_argument('--create-sample', action='store_true', help='创建示例数据库')
    parser.add_argument('--tables', type=str, help='指定要分析的表，用逗号分隔')
    parser.add_argument('--sample-limit', type=int, default=10000, help='每个表采样行数限制')
    parser.add_argument('--output', type=str, default='database_report.txt', help='输出报告文件名')
    parser.add_argument('--json', action='store_true', help='同时生成JSON格式报告')
    
    args = parser.parse_args()
    
    # 创建示例数据库
    if args.create_sample:
        db_path = 'sample_data.db'
        create_sample_database(db_path)
        print(f"\n示例数据库已创建: {db_path}")
        print("使用以下命令分析示例数据库:")
        print(f"  python main.py --db sqlite:///{db_path}")
        return
    
    # 检查数据库连接
    if not args.db:
        print("错误: 请提供数据库连接字符串")
        print("\n示例:")
        print("  SQLite: python main.py --db sqlite:///mydatabase.db")
        print("  MySQL: python main.py --db mysql+pymysql://user:pass@localhost/mydb")
        print("  PostgreSQL: python main.py --db postgresql://user:pass@localhost/mydb")
        print("\n创建示例数据库:")
        print("  python main.py --create-sample")
        return
    
    # 解析要分析的表
    tables_to_analyze = None
    if args.tables:
        tables_to_analyze = [t.strip() for t in args.tables.split(',')]
        logger.info(f"指定分析表: {tables_to_analyze}")
    
    # 创建数据库摘要器
    try:
        summarizer = DatabaseSummarizer(
            connection_string=args.db,
            sample_limit=args.sample_limit
        )
    except Exception as e:
        logger.error(f"无法连接到数据库: {e}")
        return
    
    try:
        # 分析数据库
        logger.info("开始分析数据库...")
        summary = summarizer.analyze_database(tables_to_analyze)
        
        # 生成报告
        logger.info("生成报告...")
        generator = ReportGenerator(summary)
        
        # 生成文本报告
        report = generator.generate_text_report(args.output)
        
        # 生成JSON报告
        if args.json:
            json_output = args.output.replace('.txt', '.json')
            if json_output == args.output:
                json_output = 'database_report.json'
            
            json_report = generator.generate_json_report(json_output)
            logger.info(f"JSON报告已保存到: {json_output}")
        
        # 在控制台显示报告摘要
        print("\n" + "="*60)
        print("数据库分析完成!")
        print("="*60)
        
        overview = summary.get('database_overview', {})
        quality = summary.get('data_quality', {})
        
        print(f"数据库类型: {overview.get('database_type', '未知')}")
        print(f"分析表数: {overview.get('tables_analyzed', 0)}/{overview.get('total_tables', 0)}")
        print(f"总行数: {quality.get('total_rows', 0):,}")
        print(f"总列数: {quality.get('total_columns', 0)}")
        print(f"发现数据问题: {quality.get('columns_with_issues', 0)} 列")
        print(f"分析耗时: {summary.get('analysis_duration', 0):.2f} 秒")
        print(f"详细报告: {args.output}")
        
        # 显示每个表的摘要
        tables = summary.get('tables', {})
        if tables:
            print("\n表摘要:")
            print("-"*60)
            for table_name, table_info in tables.items():
                row_count = table_info.get('row_count', 0)
                col_count = table_info.get('columns_count', 0)
                primary_keys = table_info.get('primary_keys', [])
                pk_str = f" PK:{len(primary_keys)}" if primary_keys else ""
                print(f"  {table_name:<20} {row_count:>8,} 行 {col_count:>3} 列{pk_str}")
        
        print("\n分析完成!")
        
    except Exception as e:
        logger.error(f"分析过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 关闭连接
        summarizer.close()

if __name__ == "__main__":
    main()