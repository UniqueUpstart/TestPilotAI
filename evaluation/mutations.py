"""Each mutant is one independent source edit. Original never overwritten."""
MUTANTS=[
('M01','degree conversion','degrees * math.pi / 180.0','degrees * math.pi / 360.0'),
('M02','sin rad mode ignored',"if self.angle_mode == 'deg' else val","if True else val"),
('M03','power operator','expression.replace(\'^\', \'**\')','expression.replace(\'^\', \'*\')'),
('M04','factorial zero branch removed (equivalent)','if n_int == 0 or n_int == 1:','if n_int == 1:'),
('M05','factorial product','result *= i','result += i'),
('M06','delete behavior','self.current = self.current[:-1]','self.current = self.current[1:]'),
('M07','absolute value','res = abs(val)','res = val'),
('M08','small value format','return f"{result:.6e}"','return "0"'),
('M09','logarithm base','res = math.log10(val)','res = math.log(val)'),
('M10','clear behavior',"self.current = '0'\n        self.history = ''\n        self.is_new_calculation = True\n        self.update_display()","self.current = '1'\n        self.history = ''\n        self.is_new_calculation = True\n        self.update_display()"),
('M11','factorial zero wrong','return 1.0\n        result = 1.0','return 0.0\n        result = 1.0')]
# M04 is observationally equivalent (empty loop returns 1) and excluded a priori.
