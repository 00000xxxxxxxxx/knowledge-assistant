# 评测报告

> 生成时间：2026-12-16 21:45:13

| 指标 | 值 |
|---|---|
| 样本数 | 9 |
| 正样本数 | 8 |
| 召回命中率 | 0.75 |
| 假拒答率 | 0.0 |
| 引用条数 | 21 |
| 引用支撑率 | 0.7619 |
| 引用可追溯率 | 0.5 |
| 负样本数 | 1 |
| 拒答正确率 | 1.0 |
| 误答率 | 0.0 |
| P95延迟ms | 20829 |

## 明细

| id | 问题 | 拒答 | 召回命中 | 引用来源 | 引用支撑 | 耗时ms |
|---|---|---|---|---|---|---|
| m01 | 那它什么时候会重新计算？ | False | True | vue-guide/essentials/computed.md,vue-guide/extras/composition-api-faq.md,vue-guide/extras/reactivity-in-depth.md | [1]✗ [2]✓ [3]✓ [5]✗ | 14011 |
| m02 | deep 选项是做什么用的？ | False | True | vue-guide/essentials/watchers.md | [1]✓ | 8693 |
| m03 | 那复选框组要怎么绑定？ | False | True | vue-guide/essentials/forms.md | [1]✓ [2]✓ | 20829 |
| m04 | 那什么时候应该用后者？ | False | True | vue-guide/best-practices/performance.md,vue-guide/built-ins/transition.md,vue-guide/essentials/conditional.md,vue-guide/extras/composition-api-faq.md,vue-guide/scaling-up/ssr.md | [1]✓ [2]✓ [3]✗ [4]✓ [5]✓ | 13448 |
| m05 | 那 created 里能拿到 DOM 吗？ | False | False | vue-api/built-in-special-attributes.md,vue-guide/extras/reactivity-in-depth.md | [1]✗ [3]✓ | 7965 |
| m06 | 子组件要怎么声明这些数据？ | False | False | vue-guide/components/props.md,vue-guide/components/slots.md,vue-guide/essentials/reactivity-fundamentals.md,vue-guide/extras/composition-api-faq.md | [1]✓ [2]✓ [4]✗ [5]✓ | 11969 |
| m07 | getter 和 setter 分别在什么时候触发？ | False | True | vue-guide/components/v-model.md,vue-guide/essentials/computed.md | [2]✓ [5]✓ | 8522 |
| m08 | 那 .number 修饰符有什么作用？ | False | True | vue-guide/essentials/forms.md | [1]✓ | 7237 |
| m09 | 那你们公司内部的代码规范是什么？ | True | None | - | - | 1142 |