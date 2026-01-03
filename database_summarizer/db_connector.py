# db_connector.py
from sqlalchemy import create_engine, MetaData, inspect, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine.reflection import Inspector
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
import logging
from urllib.parse import urlparse
import warnings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseConnector:
    """通用数据库连接器"""
    
    def __init__(self, connection_string: str, sample_limit: int = 10000):
        """
        初始化数据库连接器
        
        Args:
            connection_string: 数据库连接字符串
                SQLite: sqlite:///path/to/database.db
                MySQL: mysql+pymysql://user:pass@host:port/database
                PostgreSQL: postgresql://user:pass@host:port/database
            sample_limit: 采样限制（避免大表内存溢出）
        """
        self.connection_string = connection_string
        self.sample_limit = sample_limit
        self.engine = None
        self.metadata = MetaData()
        self.inspector: Optional[Inspector] = None
        self._connect()
        
    def _connect(self):
        """建立数据库连接"""
        try:
            # 解析连接字符串
            parsed = urlparse(self.connection_string)
            
            # 根据数据库类型设置引擎参数
            engine_params = {
                'echo': False,
                'pool_pre_ping': True,
            }
            
            # SQLite特殊处理
            if 'sqlite' in self.connection_string:
                engine_params['connect_args'] = {'check_same_thread': False}
            
            self.engine = create_engine(self.connection_string, **engine_params)
            self.inspector = inspect(self.engine)
            
            # 测试连接
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                
            logger.info(f"成功连接到数据库: {parsed.hostname or 'SQLite文件'}")
            
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            raise
    
    def get_all_tables(self) -> List[str]:
        """获取所有表名"""
        try:
            tables = self.inspector.get_table_names()
            logger.info(f"发现 {len(tables)} 个表")
            return tables
        except Exception as e:
            logger.error(f"获取表名失败: {e}")
            return []
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """获取表的完整结构信息"""
        try:
            # 获取列信息
            columns_info = []
            try:
                columns = self.inspector.get_columns(table_name)
                for col in columns:
                    if isinstance(col, dict):
                        columns_info.append(col)
                    else:
                        # 如果不是字典，转换为字典
                        columns_info.append({
                            'name': getattr(col, 'name', ''),
                            'type': getattr(col, 'type', ''),
                            'nullable': getattr(col, 'nullable', True)
                        })
            except Exception as e:
                logger.warning(f"获取表 {table_name} 列信息失败: {e}")
                # 备用方法：通过SQL查询获取
                try:
                    if 'sqlite' in self.connection_string:
                        query = f"PRAGMA table_info({table_name})"
                        result = pd.read_sql_query(query, self.engine)
                        for _, row in result.iterrows():
                            columns_info.append({
                                'name': row['name'],
                                'type': row['type'] or 'TEXT',
                                'nullable': not row['notnull']
                            })
                except Exception as e2:
                    logger.error(f"备用方法也失败: {e2}")
            
            # 获取主键
            primary_keys = []
            try:
                pk_info = self.inspector.get_pk_constraint(table_name)
                if isinstance(pk_info, dict) and 'constrained_columns' in pk_info:
                    primary_keys = pk_info['constrained_columns']
            except Exception as e:
                logger.warning(f"获取表 {table_name} 主键失败: {e}")
            
            # 获取外键
            foreign_keys = []
            try:
                foreign_keys = self.inspector.get_foreign_keys(table_name)
            except Exception as e:
                logger.warning(f"获取表 {table_name} 外键失败: {e}")
            
            # 获取索引
            indexes = []
            try:
                indexes = self.inspector.get_indexes(table_name)
            except Exception as e:
                logger.warning(f"获取表 {table_name} 索引失败: {e}")
            
            schema = {
                'table_name': table_name,
                'columns': columns_info,
                'primary_keys': primary_keys,
                'foreign_keys': foreign_keys,
                'indexes': indexes,
                'row_count': self.get_table_row_count(table_name)
            }
            
            return schema
        except Exception as e:
            logger.error(f"获取表 {table_name} 结构失败: {e}")
            return {'table_name': table_name, 'columns': []}
        
    def get_table_data_sample(self, table_name: str, limit: int = None) -> pd.DataFrame:
        """获取表的样本数据"""
        if limit is None:
            limit = self.sample_limit
            
        try:
            query = f"SELECT * FROM {table_name} LIMIT {limit}"
            df = pd.read_sql_query(query, self.engine)
            logger.info(f"表 {table_name}: 采样 {len(df)} 行数据")
            return df
        except Exception as e:
            logger.warning(f"获取表 {table_name} 数据失败: {e}")
            return pd.DataFrame()
    
    def get_table_row_count(self, table_name: str) -> int:
        """获取表的总行数"""
        try:
            query = f"SELECT COUNT(*) as count FROM {table_name}"
            result = pd.read_sql_query(query, self.engine)
            return int(result.iloc[0]['count'])
        except Exception as e:
            logger.warning(f"获取表 {table_name} 行数失败: {e}")
            return 0
    
    def get_column_distinct_values(self, table_name: str, column_name: str, limit: int = 20) -> List[Any]:
        """获取列的不同值（去重）"""
        try:
            query = f"SELECT DISTINCT {column_name} FROM {table_name} LIMIT {limit}"
            result = pd.read_sql_query(query, self.engine)
            return result[column_name].tolist()
        except Exception as e:
            logger.warning(f"获取列 {column_name} 不同值失败: {e}")
            return []
    
    def close(self):
        """关闭数据库连接"""
        if self.engine:
            self.engine.dispose()
            logger.info("数据库连接已关闭")