"""独立数学需求及状态序列，预期值不调用被测程序。"""
import math
def E(id, group, expr, expected, mode='deg', rationale=''):
    return dict(id=id, group=group, mode=mode, expr=expr, expected=expected, rationale=rationale)
def S(id, group, actions, expected, rationale=''):
    return dict(id=id, group=group, mode='deg', actions=actions, expected=expected, rationale=rationale)
# Traditional equivalence partitions + boundary examples, fixed without execution feedback.
baseline=[
E('B01','arithmetic','1+2',3),E('B02','arithmetic','5-3',2),E('B03','arithmetic','3×4',12),E('B04','arithmetic','8÷2',4),
E('B05','arithmetic','2^3',8),E('B06','arithmetic','(2+3)*4',20),E('B07','domain','1/0','错误'),
E('B08','function','sin(30)',.5),E('B09','function','cos(60)',.5),E('B10','function','tan(45)',1),
E('B11','function','sqrt(4)',2),E('B12','domain','sqrt(-1)','错误'),E('B13','function','log(100)',2),
E('B14','domain','log(0)','错误'),E('B15','function','ln(e)',1),E('B16','function','factorial(0)',1),
E('B17','function','factorial(1)',1),E('B18','function','factorial(5)',120),E('B19','domain','factorial(-1)','错误'),
E('B20','domain','factorial(1.5)','错误'),E('B21','function','abs(-5)',5),E('B22','precision','0.1+0.2',.3),
S('B23','state',[['num','1'],['num','2'],['delete']],1),S('B24','state',[['num','9'],['clear']],0)]
