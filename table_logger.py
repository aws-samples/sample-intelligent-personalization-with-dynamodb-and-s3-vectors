from datetime import datetime

class TableLogger:
    def __init__(self, title, columns):
        self.title = title
        self.columns = columns
        self.rows = []
        self.start_time = datetime.now()
        
    def print_header(self):
        """Print table header"""
        print("\n" + "=" * 80)
        print(f"                          {self.title}")
        print("=" * 80)
        
        # Print column headers
        header = ""
        for col, width in self.columns.items():
            header += f"{col:<{width}} "
        print(header)
        print("-" * 80)
    
    def add_row(self, **kwargs):
        """Add a row to the table"""
        row = ""
        for col, width in self.columns.items():
            value = kwargs.get(col.lower().replace(' ', '_'), "")
            row += f"{str(value):<{width}} "
        print(row)
        self.rows.append(kwargs)
    
    def print_footer(self, status, total_time):
        """Print table footer"""
        print("-" * 80)
        print(f"RESULT: {status} | Total Time: {total_time:.2f} seconds")
        print("=" * 80)

def log_operation(operation_name, func, *args, **kwargs):
    """Execute operation with table logging"""
    logger = TableLogger(f"{operation_name.upper()} EXECUTION LOG", {
        "Time": 10,
        "Operation": 25,
        "Status": 12,
        "Duration": 10,
        "Details": 20
    })
    
    logger.print_header()
    start_time = datetime.now()
    
    try:
        logger.add_row(
            time=start_time.strftime("%H:%M:%S"),
            operation="Starting",
            status="INIT",
            duration="0.0s",
            details="Initializing..."
        )
        
        result = func(*args, **kwargs)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        if result:
            logger.add_row(
                time=end_time.strftime("%H:%M:%S"),
                operation="Completed",
                status="SUCCESS",
                duration=f"{duration:.1f}s",
                details="Operation successful"
            )
            logger.print_footer("SUCCESS", duration)
        else:
            logger.add_row(
                time=end_time.strftime("%H:%M:%S"),
                operation="Failed",
                status="ERROR",
                duration=f"{duration:.1f}s",
                details="Operation failed"
            )
            logger.print_footer("FAILED", duration)
        
        return result
        
    except Exception as e:
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        logger.add_row(
            time=end_time.strftime("%H:%M:%S"),
            operation="Exception",
            status="ERROR",
            duration=f"{duration:.1f}s",
            details=str(e)[:20]
        )
        logger.print_footer("ERROR", duration)
        return False