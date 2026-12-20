# 评测报告

> 生成时间：2026-12-16 21:47:20

| 指标 | 值 |
|---|---|
| 样本数 | 9 |
| 正样本数 | 8 |
| 召回命中率 | 0.75 |
| 假拒答率 | 0.0 |
| 引用条数 | 16 |
| 引用支撑率 | 0.9375 |
| 引用可追溯率 | 0.875 |
| 负样本数 | 1 |
| 拒答正确率 | 1.0 |
| 误答率 | 0.0 |
| P95延迟ms | 19130 |

## 明细

| id | 问题 | 拒答 | 召回命中 | 引用来源 | 引用支撑 | 耗时ms |
|---|---|---|---|---|---|---|
| m01 | 那它什么时候会重新计算？ | False | True | vue-api/options-state.md,vue-guide/best-practices/performance.md,vue-guide/essentials/computed.md | [1]✗ [3]✓ [4]✓ [5]✓ | 19130 |
| m02 | deep 选项是做什么用的？ | False | True | vue-guide/essentials/watchers.md | [1]✓ | 12661 |
| m03 | 那复选框组要怎么绑定？ | False | True | vue-guide/essentials/forms.md | [1]✓ [2]✓ | 19094 |
| m04 | 那什么时候应该用后者？ | False | True | vue-guide/essentials/conditional.md | [2]✓ | 7649 |
| m05 | 那 created 里能拿到 DOM 吗？ | False | False | vue-guide/reusability/custom-directives.md | [3]✓ | 9017 |
| m06 | 子组件要怎么声明这些数据？ | False | False | vue-api/options-state.md,vue-guide/components/props.md,vue-guide/components/provide-inject.md,vue-guide/components/slots.md | [1]✓ [2]✓ [4]✓ [5]✓ | 11059 |
| m07 | getter 和 setter 分别在什么时候触发？ | False | True | vue-guide/components/v-model.md,vue-guide/essentials/computed.md | [2]✓ [5]✓ | 6712 |
| m08 | 那 .number 修饰符有什么作用？ | False | True | vue-guide/essentials/forms.md | [1]✓ | 12589 |
| m09 | 那你们公司内部的代码规范是什么？ | True | None | - | - | 3840 |