# -*- coding: utf-8 -*-
"""
多线程批次请求工具

目标：
- 用线程池并发请求不同批次
- 但按批次号顺序产出结果，便于主线程按顺序写入文件/数据库并更新断点
"""

from __future__ import annotations

from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED, Future
from typing import Callable, Dict, Iterator, List, Optional, Tuple, Any


@dataclass(frozen=True)
class BatchResult:
    batch_idx: int
    phone_list: List[str]
    result: Dict[str, Any]


def iter_ordered_batch_results(
    *,
    batches: List[Dict[str, str]],
    start_batch: int,
    fetch: Callable[[Dict[str, str]], Dict[str, Any]],
    max_workers: int,
) -> Iterator[BatchResult]:
    """
    并发请求 batches[start_batch-1:]，并按 batch_idx 顺序 yield 结果。

    注意：此函数只负责并发与顺序输出，不做“遇错中断”的策略，由调用方决定是否 break。
    """
    if max_workers < 1:
        raise ValueError("max_workers must be >= 1")

    total_batches = len(batches)
    if total_batches == 0:
        return

    if start_batch < 1 or start_batch > total_batches:
        raise ValueError(f"start_batch out of range: {start_batch}/{total_batches}")

    def _submit(executor: ThreadPoolExecutor, batch_idx: int) -> Tuple[Future, List[str]]:
        batch = batches[batch_idx - 1]
        phone_list = list(batch.keys())
        future = executor.submit(fetch, batch)
        return future, phone_list

    futures: Dict[Future, int] = {}
    phone_lists: Dict[int, List[str]] = {}
    completed: Dict[int, Dict[str, Any]] = {}

    next_to_submit = start_batch
    next_to_yield = start_batch

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 预填充窗口
        while next_to_submit <= total_batches and len(futures) < max_workers:
            fut, plist = _submit(executor, next_to_submit)
            futures[fut] = next_to_submit
            phone_lists[next_to_submit] = plist
            next_to_submit += 1

        try:
            while futures:
                done, _ = wait(futures.keys(), return_when=FIRST_COMPLETED)

                for fut in done:
                    batch_idx = futures.pop(fut)
                    try:
                        completed[batch_idx] = fut.result()
                    except Exception as e:
                        completed[batch_idx] = {
                            "errno": -1,
                            "errmsg": str(e),
                            "show_msg": str(e),
                        }

                # 补充提交，保持窗口
                while next_to_submit <= total_batches and len(futures) < max_workers:
                    fut, plist = _submit(executor, next_to_submit)
                    futures[fut] = next_to_submit
                    phone_lists[next_to_submit] = plist
                    next_to_submit += 1

                # 按顺序输出已完成的批次
                while next_to_yield in completed:
                    result = completed.pop(next_to_yield)
                    plist = phone_lists.pop(next_to_yield, [])
                    yield BatchResult(batch_idx=next_to_yield, phone_list=plist, result=result)
                    next_to_yield += 1
        finally:
            # 如果上层 break，尽力取消尚未开始的任务（已运行的无法强制终止）
            for fut in futures:
                fut.cancel()
