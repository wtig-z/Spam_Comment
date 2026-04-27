from abc import ABC, abstractmethod

class TaskStrategy:
    def execute(self, reqData: dict) -> str:
        """
        根据解析后的 reqData 执行特定任务，输出 text 字符串
        :param reqData: 解析后的 JSON 字典
        :return: 输出的字符串（text）
        """
        pass
