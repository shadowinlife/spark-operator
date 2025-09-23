from sqlalchemy import Column, String, Date, Enum, Float

from app_init import db


class StockBasic(db.Model):
    __tablename__ = 'stock_basic'

    __table_args__ = (
        db.PrimaryKeyConstraint('ts_code'),
        {
            'comment': '上市公司',
            'mysql_charset': 'utf8mb4',
            'mysql_collate': 'utf8mb4_unicode_ci'
         }
    )

    ts_code = Column(String(20), primary_key=True, comment="TS代码")
    symbol = Column(String(20), nullable=False, index=True, comment="股票代码")
    name = Column(String(100), nullable=False, index=True, comment="股票名称")
    area = Column(String(50), nullable=True, comment="地域")
    industry = Column(String(100), nullable=True, comment="所属行业")
    fullname = Column(String(200), nullable=True, comment="股票全称")
    enname = Column(String(200), nullable=True, comment="英文全称")
    cnspell = Column(String(100), nullable=False, comment="拼音缩写")
    market = Column(String(50), nullable=False, comment="市场类型（主板/创业板/科创板/CDR）")
    exchange = Column(String(20), nullable=True, comment="交易所代码")
    curr_type = Column(String(10), nullable=True, comment="交易货币")
    list_status = Column(Enum('L', 'D', 'P'), nullable=True, comment="上市状态 L上市 D退市 P暂停上市")
    list_date = Column(Date, nullable=False, comment="上市日期")
    delist_date = Column(Date, nullable=True, comment="退市日期")
    is_hs = Column(Enum('N', 'H', 'S'), nullable=True, comment="是否沪深港通标的，N否 H沪股通 S深股通")
    act_name = Column(String(100), nullable=False, comment="实控人名称")
    act_ent_type = Column(String(100), nullable=False, comment="实控人企业性质")


class StockDailyData(db.Model):
    __tablename__ = "stock_daily_data"
    __table_args__ = (
        db.PrimaryKeyConstraint('ts_code', 'trade_date'),
        {
            'comment': '股票每日行情及技术指标',
            'mysql_charset': 'utf8mb4',
            'mysql_collate': 'utf8mb4_unicode_ci'
         }
    )

    ts_code = Column(String(20), primary_key=True, comment="股票代码")  # 股票代码
    trade_date = Column(String(8), primary_key=True, comment="交易日期")  # 交易日期

    open = Column(Float, nullable=False, comment="开盘价")  # 开盘价
    open_hfq = Column(Float, nullable=False, comment="开盘价（后复权）")  # 开盘价（后复权）
    open_qfq = Column(Float, nullable=False, comment="开盘价（前复权）")  # 开盘价（前复权）
    high = Column(Float, nullable=False, comment="最高价")  # 最高价
    high_hfq = Column(Float, nullable=False, comment="最高价（后复权）")  # 最高价（后复权）
    high_qfq = Column(Float, nullable=False, comment="最高价（前复权）")  # 最高价（前复权）
    low = Column(Float, nullable=False, comment="最低价")  # 最低价
    low_hfq = Column(Float, nullable=False, comment="最低价（后复权）")  # 最低价（后复权）
    low_qfq = Column(Float, nullable=False, comment="最低价（前复权）")  # 最低价（前复权）
    close = Column(Float, nullable=False, comment="收盘价")  # 收盘价
    close_hfq = Column(Float, nullable=False, comment="收盘价（后复权）")  # 收盘价（后复权）
    close_qfq = Column(Float, nullable=False, comment="收盘价（前复权）")  # 收盘价（前复权）
    pre_close = Column(Float, nullable=False, comment="昨收价(前复权)")  # 昨收价(前复权)
    change = Column(Float, nullable=False, comment="涨跌额")  # 涨跌额
    pct_chg = Column(Float, nullable=False, comment="涨跌幅")  # 涨跌幅
    vol = Column(Float, nullable=False, comment="成交量 （手）")  # 成交量
    amount = Column(Float, nullable=False, comment="成交额 （千元）")  # 成交额
    turnover_rate = Column(Float, nullable=False, comment="换手率（%）")  # 换手率
    turnover_rate_f = Column(Float, nullable=False, comment="换手率（自由流通股）")  # 换手率（自由流通股）
    volume_ratio = Column(Float, nullable=False, comment="量比")  # 量比
    pe = Column(Float, nullable=True, comment="市盈率（亏损的PE为空）")  # 市盈率
    pe_ttm = Column(Float, nullable=True, comment="市盈率（TTM）")  # 市盈率（TTM）
    pb = Column(Float, nullable=True, comment="市净率")  # 市净率
    ps = Column(Float, nullable=True, comment="市销率")  # 市销率
    ps_ttm = Column(Float, nullable=True, comment="市销率（TTM）")  # 市销率（TTM）
    dv_ratio = Column(Float, nullable=True, comment="股息率 （%）")  # 股息率
    dv_ttm = Column(Float, nullable=True, comment="股息率（TTM）（%）")  # 股息率（TTM）
    total_share = Column(Float, nullable=False, comment="总股本 （万股）")  # 总股本
    float_share = Column(Float, nullable=False, comment="流通股本 （万股）")  # 流通股本
    free_share = Column(Float, nullable=False, comment="自由流通股本 （万）")  # 自由流通股本
    total_mv = Column(Float, nullable=False, comment="总市值 （万元）")  # 总市值
    circ_mv = Column(Float, nullable=False, comment="流通市值（万元）")  # 流通市值
    adj_factor = Column(Float, nullable=False, comment="复权因子")  # 复权因子

    # 振动升降指标
    asi_bfq = Column(Float, nullable=False, comment="振动升降指标（未复权）")
    asi_hfq = Column(Float, nullable=False, comment="振动升降指标（后复权）")
    asi_qfq = Column(Float, nullable=False, comment="振动升降指标（前复权）")
    asit_bfq = Column(Float, nullable=False, comment="振动升降指标（未复权）")
    asit_hfq = Column(Float, nullable=False, comment="振动升降指标（后复权）")
    asit_qfq = Column(Float, nullable=False, comment="振动升降指标（前复权）")

    # 真实波动平均值
    atr_bfq = Column(Float, nullable=False, comment="真实波动N日平均值（未复权）")
    atr_hfq = Column(Float, nullable=False, comment="真实波动N日平均值（后复权）")
    atr_qfq = Column(Float, nullable=False, comment="真实波动N日平均值（前复权）")

    # BBI多空指标
    bbi_bfq = Column(Float, nullable=False, comment="BBI多空指标（未复权）")
    bbi_hfq = Column(Float, nullable=False, comment="BBI多空指标（后复权）")
    bbi_qfq = Column(Float, nullable=False, comment="BBI多空指标（前复权）")

    # BIAS乖离率
    bias1_bfq = Column(Float, nullable=False, comment="BIAS乖离率（未复权）")
    bias1_hfq = Column(Float, nullable=False, comment="BIAS乖离率（后复权）")
    bias1_qfq = Column(Float, nullable=False, comment="BIAS乖离率（前复权）")
    bias2_bfq = Column(Float, nullable=False, comment="BIAS乖离率（未复权）")
    bias2_hfq = Column(Float, nullable=False, comment="BIAS乖离率（后复权）")
    bias2_qfq = Column(Float, nullable=False, comment="BIAS乖离率（前复权）")
    bias3_bfq = Column(Float, nullable=False, comment="BIAS乖离率（未复权）")
    bias3_hfq = Column(Float, nullable=False, comment="BIAS乖离率（后复权）")
    bias3_qfq = Column(Float, nullable=False, comment="BIAS乖离率（前复权）")

    # BOLL指标
    boll_lower_bfq = Column(Float, nullable=False, comment="BOLL布林带下轨（未复权）")
    boll_lower_hfq = Column(Float, nullable=False, comment="BOLL布林带下轨（后复权）")
    boll_lower_qfq = Column(Float, nullable=False, comment="BOLL布林带下轨（前复权）")
    boll_mid_bfq = Column(Float, nullable=False, comment="BOLL布林带中轨（未复权）")
    boll_mid_hfq = Column(Float, nullable=False, comment="BOLL布林带中轨（后复权）")
    boll_mid_qfq = Column(Float, nullable=False, comment="BOLL布林带中轨（前复权）")
    boll_upper_bfq = Column(Float, nullable=False, comment="BOLL布林带上轨（未复权）")
    boll_upper_hfq = Column(Float, nullable=False, comment="BOLL布林带上轨（后复权）")
    boll_upper_qfq = Column(Float, nullable=False, comment="BOLL布林带上轨（前复权）")

    # BRAR情绪指标
    brar_ar_bfq = Column(Float, nullable=False, comment="BRAR情绪指标AR（未复权）")
    brar_ar_hfq = Column(Float, nullable=False, comment="BRAR情绪指标AR（后复权）")
    brar_ar_qfq = Column(Float, nullable=False, comment="BRAR情绪指标AR（前复权）")
    brar_br_bfq = Column(Float, nullable=False, comment="BRAR情绪指标BR（未复权）")
    brar_br_hfq = Column(Float, nullable=False, comment="BRAR情绪指标BR（后复权）")
    brar_br_qfq = Column(Float, nullable=False, comment="BRAR情绪指标BR（前复权）")

    # CCI指标
    cci_bfq = Column(Float, nullable=False, comment="顺势指标（未复权）")
    cci_hfq = Column(Float, nullable=False, comment="顺势指标（后复权）")
    cci_qfq = Column(Float, nullable=False, comment="顺势指标（前复权）")

    # CR价格动量指标
    cr_bfq = Column(Float, nullable=False, comment="CR价格动量指标（未复权）")
    cr_hfq = Column(Float, nullable=False, comment="CR价格动量指标（后复权）")
    cr_qfq = Column(Float, nullable=False, comment="CR价格动量指标（前复权）")

    # 平行线差指标
    dfma_dif_bfq = Column(Float, nullable=False, comment="平行线差指标DIF（未复权）")
    dfma_dif_hfq = Column(Float, nullable=False, comment="平行线差指标DIF（后复权）")
    dfma_dif_qfq = Column(Float, nullable=False, comment="平行线差指标DIF（前复权）")
    dfma_difma_bfq = Column(Float, nullable=False, comment="平行线差指标DIFMA（未复权）")
    dfma_difma_hfq = Column(Float, nullable=False, comment="平行线差指标DIFMA（后复权）")
    dfma_difma_qfq = Column(Float, nullable=False, comment="平行线差指标DIFMA（前复权）")

    # DMI动向指标
    dmi_adx_bfq = Column(Float, nullable=False, comment="动向指标ADX（未复权）")
    dmi_adx_hfq = Column(Float, nullable=False, comment="动向指标ADX（后复权）")
    dmi_adx_qfq = Column(Float, nullable=False, comment="动向指标ADX（前复权）")
    dmi_adxr_bfq = Column(Float, nullable=False, comment="动向指标ADXR（未复权）")
    dmi_adxr_hfq = Column(Float, nullable=False, comment="动向指标ADXR（后复权）")
    dmi_adxr_qfq = Column(Float, nullable=False, comment="动向指标ADXR（前复权）")
    dmi_mdi_bfq = Column(Float, nullable=False, comment="动向指标MDI（未复权）")
    dmi_mdi_hfq = Column(Float, nullable=False, comment="动向指标MDI（后复权）")
    dmi_mdi_qfq = Column(Float, nullable=False, comment="动向指标MDI（前复权）")
    dmi_pdi_bfq = Column(Float, nullable=False, comment="动向指标PDI（未复权）")
    dmi_pdi_hfq = Column(Float, nullable=False, comment="动向指标PDI（后复权）")
    dmi_pdi_qfq = Column(Float, nullable=False, comment="动向指标PDI（前复权）")

    # 连涨/连跌天数
    downdays = Column(Float, nullable=False, comment="连跌天数")
    updays = Column(Float, nullable=False, comment="连涨天数")

    # 区间震荡线
    dpo_bfq = Column(Float, nullable=False, comment="区间震荡线（未复权）")
    dpo_hfq = Column(Float, nullable=False, comment="区间震荡线（后复权）")
    dpo_qfq = Column(Float, nullable=False, comment="区间震荡线（前复权）")
    madpo_bfq = Column(Float, nullable=False, comment="区间震荡线（未复权）")
    madpo_hfq = Column(Float, nullable=False, comment="区间震荡线（后复权）")
    madpo_qfq = Column(Float, nullable=False, comment="区间震荡线（前复权）")

    # 指数移动平均（EMA）
    ema_bfq_10 = Column(Float, nullable=False, comment="指数移动平均（未复权，N=10）")
    ema_bfq_20 = Column(Float, nullable=False, comment="指数移动平均（未复权，N=20）")
    ema_bfq_250 = Column(Float, nullable=False, comment="指数移动平均（未复权，N=250）")
    ema_bfq_30 = Column(Float, nullable=False, comment="指数移动平均（未复权，N=30）")
    ema_bfq_5 = Column(Float, nullable=False, comment="指数移动平均（未复权，N=5）")
    ema_bfq_60 = Column(Float, nullable=False, comment="指数移动平均（未复权，N=60）")
    ema_bfq_90 = Column(Float, nullable=False, comment="指数移动平均（未复权，N=90）")

    ema_hfq_10 = Column(Float, nullable=False, comment="指数移动平均（后复权，N=10）")
    ema_hfq_20 = Column(Float, nullable=False, comment="指数移动平均（后复权，N=20）")
    ema_hfq_250 = Column(Float, nullable=False, comment="指数移动平均（后复权，N=250）")
    ema_hfq_30 = Column(Float, nullable=False, comment="指数移动平均（后复权，N=30）")
    ema_hfq_5 = Column(Float, nullable=False, comment="指数移动平均（后复权，N=5）")
    ema_hfq_60 = Column(Float, nullable=False, comment="指数移动平均（后复权，N=60）")
    ema_hfq_90 = Column(Float, nullable=False, comment="指数移动平均（后复权，N=90）")

    ema_qfq_10 = Column(Float, nullable=False, comment="指数移动平均（前复权，N=10）")
    ema_qfq_20 = Column(Float, nullable=False, comment="指数移动平均（前复权，N=20）")
    ema_qfq_250 = Column(Float, nullable=False, comment="指数移动平均（前复权，N=250）")
    ema_qfq_30 = Column(Float, nullable=False, comment="指数移动平均（前复权，N=30）")
    ema_qfq_5 = Column(Float, nullable=False, comment="指数移动平均（前复权，N=5）")
    ema_qfq_60 = Column(Float, nullable=False, comment="指数移动平均（前复权，N=60）")
    ema_qfq_90 = Column(Float, nullable=False, comment="指数移动平均（前复权，N=90）")

    # 简易波动指标（EMV）
    emv_bfq = Column(Float, nullable=False, comment="简易波动指标（未复权）")
    emv_hfq = Column(Float, nullable=False, comment="简易波动指标（后复权）")
    emv_qfq = Column(Float, nullable=False, comment="简易波动指标（前复权）")
    maemv_bfq = Column(Float, nullable=False, comment="简易波动指标（未复权）")
    maemv_hfq = Column(Float, nullable=False, comment="简易波动指标（后复权）")
    maemv_qfq = Column(Float, nullable=False, comment="简易波动指标（前复权）")

    # EMA指数平均数指标
    expma_12_bfq = Column(Float, nullable=False, comment="EMA指数平均数（未复权）")
    expma_12_hfq = Column(Float, nullable=False, comment="EMA指数平均数（后复权）")
    expma_12_qfq = Column(Float, nullable=False, comment="EMA指数平均数（前复权）")
    expma_50_bfq = Column(Float, nullable=False, comment="EMA指数平均数（未复权）")
    expma_50_hfq = Column(Float, nullable=False, comment="EMA指数平均数（后复权）")
    expma_50_qfq = Column(Float, nullable=False, comment="EMA指数平均数（前复权）")

    # KDJ指标
    kdj_bfq = Column(Float, nullable=False, comment="KDJ指标（未复权）")
    kdj_hfq = Column(Float, nullable=False, comment="KDJ指标（后复权）")
    kdj_qfq = Column(Float, nullable=False, comment="KDJ指标（前复权）")
    kdj_d_bfq = Column(Float, nullable=False, comment="KDJ指标D（未复权）")
    kdj_d_hfq = Column(Float, nullable=False, comment="KDJ指标D（后复权）")
    kdj_d_qfq = Column(Float, nullable=False, comment="KDJ指标D（前复权）")
    kdj_k_bfq = Column(Float, nullable=False, comment="KDJ指标K（未复权）")
    kdj_k_hfq = Column(Float, nullable=False, comment="KDJ指标K（后复权）")
    kdj_k_qfq = Column(Float, nullable=False, comment="KDJ指标K（前复权）")

    # 肯特纳交易通道
    ktn_down_bfq = Column(Float, nullable=False, comment="肯特纳通道下轨（未复权）")
    ktn_down_hfq = Column(Float, nullable=False, comment="肯特纳通道下轨（后复权）")
    ktn_down_qfq = Column(Float, nullable=False, comment="肯特纳通道下轨（前复权）")
    ktn_mid_bfq = Column(Float, nullable=False, comment="肯特纳通道中轨（未复权）")
    ktn_mid_hfq = Column(Float, nullable=False, comment="肯特纳通道中轨（后复权）")
    ktn_mid_qfq = Column(Float, nullable=False, comment="肯特纳通道中轨（前复权）")
    ktn_upper_bfq = Column(Float, nullable=False, comment="肯特纳通道上轨（未复权）")
    ktn_upper_hfq = Column(Float, nullable=False, comment="肯特纳通道上轨（后复权）")
    ktn_upper_qfq = Column(Float, nullable=False, comment="肯特纳通道上轨（前复权）")

    # 连续最高/最低周期
    lowdays = Column(Float, nullable=False, comment="近多少周期内最低价")
    topdays = Column(Float, nullable=False, comment="近多少周期内最高价")

    # 简单移动平均（MA）
    ma_bfq_10 = Column(Float, nullable=False, comment="简单移动平均（未复权，N=10）")
    ma_bfq_20 = Column(Float, nullable=False, comment="简单移动平均（未复权，N=20）")
    ma_bfq_250 = Column(Float, nullable=False, comment="简单移动平均（未复权，N=250）")
    ma_bfq_30 = Column(Float, nullable=False, comment="简单移动平均（未复权，N=30）")
    ma_bfq_5 = Column(Float, nullable=False, comment="简单移动平均（未复权，N=5）")
    ma_bfq_60 = Column(Float, nullable=False, comment="简单移动平均（未复权，N=60）")
    ma_bfq_90 = Column(Float, nullable=False, comment="简单移动平均（未复权，N=90）")

    ma_hfq_10 = Column(Float, nullable=False, comment="简单移动平均（后复权，N=10）")
    ma_hfq_20 = Column(Float, nullable=False, comment="简单移动平均（后复权，N=20）")
    ma_hfq_250 = Column(Float, nullable=False, comment="简单移动平均（后复权，N=250）")
    ma_hfq_30 = Column(Float, nullable=False, comment="简单移动平均（后复权，N=30）")
    ma_hfq_5 = Column(Float, nullable=False, comment="简单移动平均（后复权，N=5）")
    ma_hfq_60 = Column(Float, nullable=False, comment="简单移动平均（后复权，N=60）")
    ma_hfq_90 = Column(Float, nullable=False, comment="简单移动平均（后复权，N=90）")

    ma_qfq_10 = Column(Float, nullable=False, comment="简单移动平均（前复权，N=10）")
    ma_qfq_20 = Column(Float, nullable=False, comment="简单移动平均（前复权，N=20）")
    ma_qfq_250 = Column(Float, nullable=False, comment="简单移动平均（前复权，N=250）")
    ma_qfq_30 = Column(Float, nullable=False, comment="简单移动平均（前复权，N=30）")
    ma_qfq_5 = Column(Float, nullable=False, comment="简单移动平均（前复权，N=5）")
    ma_qfq_60 = Column(Float, nullable=False, comment="简单移动平均（前复权，N=60）")
    ma_qfq_90 = Column(Float, nullable=False, comment="简单移动平均（前复权，N=90）")

    # MACD指标
    macd_bfq = Column(Float, nullable=False, comment="MACD指标（未复权）")
    macd_hfq = Column(Float, nullable=False, comment="MACD指标（后复权）")
    macd_qfq = Column(Float, nullable=False, comment="MACD指标（前复权）")
    macd_dea_bfq = Column(Float, nullable=False, comment="MACD指标DEA（未复权）")
    macd_dea_hfq = Column(Float, nullable=False, comment="MACD指标DEA（后复权）")
    macd_dea_qfq = Column(Float, nullable=False, comment="MACD指标DEA（前复权）")
    macd_dif_bfq = Column(Float, nullable=False, comment="MACD指标DIF（未复权）")
    macd_dif_hfq = Column(Float, nullable=False, comment="MACD指标DIF（后复权）")
    macd_dif_qfq = Column(Float, nullable=False, comment="MACD指标DIF（前复权）")

    # 梅斯线
    mass_bfq = Column(Float, nullable=False, comment="梅斯线（未复权）")
    mass_hfq = Column(Float, nullable=False, comment="梅斯线（后复权）")
    mass_qfq = Column(Float, nullable=False, comment="梅斯线（前复权）")
    ma_mass_bfq = Column(Float, nullable=False, comment="梅斯线（未复权）")
    ma_mass_hfq = Column(Float, nullable=False, comment="梅斯线（后复权）")
    ma_mass_qfq = Column(Float, nullable=False, comment="梅斯线（前复权）")

    # MFI指标
    mfi_bfq = Column(Float, nullable=False, comment="MFI指标（未复权）")
    mfi_hfq = Column(Float, nullable=False, comment="MFI指标（后复权）")
    mfi_qfq = Column(Float, nullable=False, comment="MFI指标（前复权）")

    # 动量指标
    mtm_bfq = Column(Float, nullable=False, comment="动量指标（未复权）")
    mtm_hfq = Column(Float, nullable=False, comment="动量指标（后复权）")
    mtm_qfq = Column(Float, nullable=False, comment="动量指标（前复权）")
    mtmma_bfq = Column(Float, nullable=False, comment="动量指标（未复权）")
    mtmma_hfq = Column(Float, nullable=False, comment="动量指标（后复权）")
    mtmma_qfq = Column(Float, nullable=False, comment="动量指标（前复权）")

    # 能量潮指标（OBV）
    obv_bfq = Column(Float, nullable=False, comment="能量潮指标（未复权）")
    obv_hfq = Column(Float, nullable=False, comment="能量潮指标（后复权）")
    obv_qfq = Column(Float, nullable=False, comment="能量潮指标（前复权）")

    # 心理线指标（PSY）
    psy_bfq = Column(Float, nullable=False, comment="心理线指标（未复权）")
    psy_hfq = Column(Float, nullable=False, comment="心理线指标（后复权）")
    psy_qfq = Column(Float, nullable=False, comment="心理线指标（前复权）")
    psyma_bfq = Column(Float, nullable=False, comment="心理线指标（未复权）")
    psyma_hfq = Column(Float, nullable=False, comment="心理线指标（后复权）")
    psyma_qfq = Column(Float, nullable=False, comment="心理线指标（前复权）")

    # 变动率指标（ROC）
    roc_bfq = Column(Float, nullable=False, comment="变动率指标（未复权）")
    roc_hfq = Column(Float, nullable=False, comment="变动率指标（后复权）")
    roc_qfq = Column(Float, nullable=False, comment="变动率指标（前复权）")
    maroc_bfq = Column(Float, nullable=False, comment="变动率指标（未复权）")
    maroc_hfq = Column(Float, nullable=False, comment="变动率指标（后复权）")
    maroc_qfq = Column(Float, nullable=False, comment="变动率指标（前复权）")

    # RSI指标
    rsi_bfq_6 = Column(Float, nullable=False, comment="RSI指标（未复权，N=6）")
    rsi_bfq_12 = Column(Float, nullable=False, comment="RSI指标（未复权，N=12）")
    rsi_bfq_24 = Column(Float, nullable=False, comment="RSI指标（未复权，N=24）")
    rsi_hfq_6 = Column(Float, nullable=False, comment="RSI指标（后复权，N=6）")
    rsi_hfq_12 = Column(Float, nullable=False, comment="RSI指标（后复权，N=12）")
    rsi_hfq_24 = Column(Float, nullable=False, comment="RSI指标（后复权，N=24）")
    rsi_qfq_6 = Column(Float, nullable=False, comment="RSI指标（前复权，N=6）")
    rsi_qfq_12 = Column(Float, nullable=False, comment="RSI指标（前复权，N=12）")
    rsi_qfq_24 = Column(Float, nullable=False, comment="RSI指标（前复权，N=24）")

    # 唐安奇通道
    taq_down_bfq = Column(Float, nullable=False, comment="唐安奇通道下轨（未复权）")
    taq_down_hfq = Column(Float, nullable=False, comment="唐安奇通道下轨（后复权）")
    taq_down_qfq = Column(Float, nullable=False, comment="唐安奇通道下轨（前复权）")
    taq_mid_bfq = Column(Float, nullable=False, comment="唐安奇通道中轨（未复权）")
    taq_mid_hfq = Column(Float, nullable=False, comment="唐安奇通道中轨（后复权）")
    taq_mid_qfq = Column(Float, nullable=False, comment="唐安奇通道中轨（前复权）")
    taq_up_bfq = Column(Float, nullable=False, comment="唐安奇通道上轨（未复权）")
    taq_up_hfq = Column(Float, nullable=False, comment="唐安奇通道上轨（后复权）")
    taq_up_qfq = Column(Float, nullable=False, comment="唐安奇通道上轨（前复权）")

    # 三重指数平滑平均线（TRIX）
    trix_bfq = Column(Float, nullable=False, comment="三重指数平滑平均线（未复权）")
    trix_hfq = Column(Float, nullable=False, comment="三重指数平滑平均线（后复权）")
    trix_qfq = Column(Float, nullable=False, comment="三重指数平滑平均线（前复权）")
    trma_bfq = Column(Float, nullable=False, comment="三重指数平滑平均线（未复权）")
    trma_hfq = Column(Float, nullable=False, comment="三重指数平滑平均线（后复权）")
    trma_qfq = Column(Float, nullable=False, comment="三重指数平滑平均线（前复权）")

    # VR容量比率
    vr_bfq = Column(Float, nullable=False, comment="VR容量比率（未复权）")
    vr_hfq = Column(Float, nullable=False, comment="VR容量比率（后复权）")
    vr_qfq = Column(Float, nullable=False, comment="VR容量比率（前复权）")

    # 威廉指标（WR）
    wr_bfq = Column(Float, nullable=False, comment="威廉指标（未复权）")
    wr_hfq = Column(Float, nullable=False, comment="威廉指标（后复权）")
    wr_qfq = Column(Float, nullable=False, comment="威廉指标（前复权）")
    wr1_bfq = Column(Float, nullable=False, comment="威廉指标（未复权）")
    wr1_hfq = Column(Float, nullable=False, comment="威廉指标（后复权）")
    wr1_qfq = Column(Float, nullable=False, comment="威廉指标（前复权）")

    # 薛斯通道II
    xsii_td1_bfq = Column(Float, nullable=False, comment="薛斯通道II（未复权）")
    xsii_td1_hfq = Column(Float, nullable=False, comment="薛斯通道II（后复权）")
    xsii_td1_qfq = Column(Float, nullable=False, comment="薛斯通道II（前复权）")
    xsii_td2_bfq = Column(Float, nullable=False, comment="薛斯通道II（未复权）")
    xsii_td2_hfq = Column(Float, nullable=False, comment="薛斯通道II（后复权）")
    xsii_td2_qfq = Column(Float, nullable=False, comment="薛斯通道II（前复权）")
    xsii_td3_bfq = Column(Float, nullable=False, comment="薛斯通道II（未复权）")
    xsii_td3_hfq = Column(Float, nullable=False, comment="薛斯通道II（后复权）")
    xsii_td3_qfq = Column(Float, nullable=False, comment="薛斯通道II（前复权）")
    xsii_td4_bfq = Column(Float, nullable=False, comment="薛斯通道II（未复权）")
    xsii_td4_hfq = Column(Float, nullable=False, comment="薛斯通道II（后复权）")
    xsii_td4_qfq = Column(Float, nullable=False, comment="薛斯通道II（前复权）")

