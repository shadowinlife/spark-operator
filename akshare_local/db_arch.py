from app_init import db


class StockZhAHistQFQ(db.Model):
    """
    CREATE TABLE stock_zh_a_hist (
        `trade_date` VARCHAR(255) COMMENT '日期',
        `stock_code` VARCHAR(255) COMMENT '股票代码',
        `open` DOUBLE COMMENT '开盘',
        `close` DOUBLE COMMENT '收盘',
        `high` DOUBLE COMMENT '最高',
        `low` DOUBLE COMMENT '最低',
        `volume` BIGINT COMMENT '成交量',
        `amount` DOUBLE COMMENT '成交额',
        `amplitude` DOUBLE COMMENT '振幅',
        `pct_chg` DOUBLE COMMENT '涨跌幅',
        `chg` DOUBLE COMMENT '涨跌额',
        `turnover_rate` DOUBLE COMMENT '换手率'
    ) COMMENT='A股历史行情前复权';
    """
    __tablename__ = 'stock_zh_a_hist_qfq'
    __table_args__ = (
        db.PrimaryKeyConstraint('trade_date', 'stock_code'),
        {'comment': 'A股历史行情'}
    )

    trade_date = db.Column(db.String(255), comment='日期')
    stock_code = db.Column(db.String(255), comment='股票代码')
    open = db.Column(db.Float, comment='开盘')
    close = db.Column(db.Float, comment='收盘')
    high = db.Column(db.Float, comment='最高')
    low = db.Column(db.Float, comment='最低')
    volume = db.Column(db.BigInteger, comment='成交量')
    amount = db.Column(db.Float, comment='成交额')
    amplitude = db.Column(db.Float, comment='振幅')
    pct_chg = db.Column(db.Float, comment='涨跌幅')
    chg = db.Column(db.Float, comment='涨跌额')
    turnover_rate = db.Column(db.Float, comment='换手率')

class StockZhAHistHFQ(db.Model):
    """
    CREATE TABLE stock_zh_a_hist (
        `trade_date` VARCHAR(255) COMMENT '日期',
        `stock_code` VARCHAR(255) COMMENT '股票代码',
        `open` DOUBLE COMMENT '开盘',
        `close` DOUBLE COMMENT '收盘',
        `high` DOUBLE COMMENT '最高',
        `low` DOUBLE COMMENT '最低',
        `volume` BIGINT COMMENT '成交量',
        `amount` DOUBLE COMMENT '成交额',
        `amplitude` DOUBLE COMMENT '振幅',
        `pct_chg` DOUBLE COMMENT '涨跌幅',
        `chg` DOUBLE COMMENT '涨跌额',
        `turnover_rate` DOUBLE COMMENT '换手率'
    ) COMMENT='A股历史行情后复权';
    """
    __tablename__ = 'stock_zh_a_hist_hfq'
    __table_args__ = (
        db.PrimaryKeyConstraint('trade_date', 'stock_code'),
        {'comment': 'A股历史行情'}
    )

    trade_date = db.Column(db.String(255), comment='日期')
    stock_code = db.Column(db.String(255), comment='股票代码')
    open = db.Column(db.Float, comment='开盘')
    close = db.Column(db.Float, comment='收盘')
    high = db.Column(db.Float, comment='最高')
    low = db.Column(db.Float, comment='最低')
    volume = db.Column(db.BigInteger, comment='成交量')
    amount = db.Column(db.Float, comment='成交额')
    amplitude = db.Column(db.Float, comment='振幅')
    pct_chg = db.Column(db.Float, comment='涨跌幅')
    chg = db.Column(db.Float, comment='涨跌额')
    turnover_rate = db.Column(db.Float, comment='换手率')
