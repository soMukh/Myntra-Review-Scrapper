import os
import sys
import traceback


def error_message_detail(error, error_detail):
    try:
        _, _, exc_tb = error_detail.exc_info()

        if exc_tb is not None:
            file_name = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            error_message = "Error occurred python script name [{0}] line number [{1}] error message [{2}]".format(
                file_name, exc_tb.tb_lineno, str(error)
            )
        else:
            # Fallback if exc_tb is None
            error_message = f"Error message [{str(error)}] (no traceback info available)"
    except Exception as inner_error:
        # Catching errors during error handling itself
        error_message = f"Exception in error handler: {str(inner_error)}"

    return error_message


class CustomException(Exception):
    def __init__(self, error_message, error_detail=sys):
        """
        :param error_message: error message in string format
        :param error_detail: usually passed as sys module
        """
        super().__init__(error_message)
        self.error_message = error_message_detail(
            error_message, error_detail=error_detail
        )

    def __str__(self):
        return self.error_message
