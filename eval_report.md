# 评测报告

> 生成时间：2026-12-17 16:20:53

| 指标 | 值 |
|---|---|
| 样本数 | 107 |
| 正样本数 | 77 |
| 召回命中率 | 1.0 |
| 假拒答率 | 0.0 |
| 引用条数 | 158 |
| 引用支撑率 | 0.9367 |
| 引用可追溯率 | 0.8831 |
| 无引用作答率 | 0.0 |
| 负样本数 | 30 |
| 拒答正确率 | 0.9667 |
| 误答率 | 0.0333 |
| P95延迟ms | 20995 |
| 生成题数 | 107 |
| 生成prompt_tokens | 148927 |
| 生成completion_tokens | 13849 |
| 平均单次问答tokens | 1521 |
| 引用兜底重写题数 | 4 |
| 查询embedding_tokens | 3219 |

## 成本

| 项 | 值 |
|---|---|
| 生成 prompt / completion tokens | 148927 / 13849 |
| 查询 embedding tokens | 3219 |
| 判定器 prompt / completion tokens | 98699 / 2999 |
| 平均单次问答 tokens（生成） | 1521 |
| 单次问答成本 | ¥0.000015（107 道均摊，含查询 embedding） |
| 本次评测总成本 | ¥0.0016（含判定器 ¥0.0000） |

> 口径：阈值直接拒答的题不调模型、不产生生成成本；模型侧拒答与作答一样计入 token；每次检索的 query embedding 都算；引用兜底重写算同一次问答里的额外调用。建索引时对全量语料做的那次 embedding 是一次性成本，不在本表内。

## 明细

| id | 问题 | 拒答 | 召回命中 | 引用来源 | 引用支撑 | 耗时ms | tokens |
|---|---|---|---|---|---|---|---|
| q01 | v-if 在条件切换时，元素和它里面的组件会怎样处理？初始条件是假的话内容会被渲染吗？ | False | True | vue-api/built-in-directives.md | [3]✓ | 3885 | 1208 |
| q02 | 如果我想要把一个元素里的文字整体替换成某个变量值，而不是只更新其中一段，应该用哪个指令？它底层是设置元素的什么属性来实现的？ | False | True | vue-api/built-in-directives.md | [1]✓ | 3930 | 1440 |
| q03 | 组件因为响应式依赖变化而重新渲染后，如果我想在开发环境里调试是哪个依赖触发的，该用哪个生命周期钩子？它的回调参数是什么类型，能拿到哪些信息？ | False | True | vue-api/composition-api-lifecycle.md,vue-api/options-lifecycle.md | [3]✓ [5]✓ | 18153 | 1417 |
| q04 | 组件里用了 errorCaptured，如果想表示这个错误已经处理完、别再继续往上冒泡，也不要再触发全局的错误处理函数，钩子里该怎么返回？ | False | True | vue-api/composition-api-lifecycle.md,vue-api/options-lifecycle.md | [1]✓ [2]✓ [4]✓ [5]✓ | 12573 | 1650 |
| q05 | 在 props 里给对象或数组设置默认值时，为什么非得用工厂函数返回？这个工厂函数能收到什么参数？ | False | True | vue-api/options-state.md | [1]✓ | 20158 | 3600 |
| q06 | 用选项式 API 的 watch 监听嵌套属性时，能不能直接写 a.b.c？如果写成对象形式，回调放哪、还能加哪些配置？ | False | True | vue-api/options-state.md,vue-api/reactivity-core.md | [1]✓ [5]✓ | 14456 | 2044 |
| q07 | 我能不能在 .vue 文件里加自己项目专用的额外标签块（比如拿来写文档）？加了之后要怎么让构建流程处理它们？ | False | True | vue-api/sfc-spec.md,vue-guide/scaling-up/tooling.md | [1]✓ [3]✓ | 14886 | 3452 |
| q08 | 做无障碍适配时，文档把残障用户大致分成哪四类？视觉和听觉障碍者分别可以用哪些辅助方式？ | False | True | vue-guide/best-practices/accessibility.md | [1]✓ | 8268 | 1128 |
| q09 | 想让读屏用户能一键跳到页面的主要内容区，应该用哪个 HTML 标签，并给它配什么 ARIA role？ | False | True | vue-guide/best-practices/accessibility.md | [1]✓ [2]✓ | 8850 | 1899 |
| q10 | 表单里用图片或图标当搜索提交按钮时，怎么写才能让屏幕阅读器也识别？比如 input type=image 的 alt 和图标按钮里的文字分别该怎么处理？ | False | True | vue-guide/best-practices/accessibility.md | [1]✓ | 20995 | 1480 |
| q11 | 想优化计算属性的稳定性时，为什么不能先比较旧值再决定要不要计算？ | False | True | vue-guide/best-practices/performance.md | [1]✓ | 16969 | 1342 |
| q12 | 在 Vue 项目里，碰到用户传来的 HTML、JS 或 CSS，最核心的安全原则是什么？对第三方依赖又该怎么查，避免它们影响 DOM 渲染？ | False | True | vue-api/built-in-directives.md,vue-guide/best-practices/security.md,vue-guide/extras/web-components.md | [1]✓ [2]✓ [4]✓ [5]✗ | 21449 | 2012 |
| q13 | 被 KeepAlive 缓存的组件，切走时不会被卸载而是变成什么状态？切回来时又会怎样？用 Composition API 的话该用哪两个钩子来监听？ | False | True | vue-api/composition-api-lifecycle.md,vue-guide/built-ins/keep-alive.md | [1]✓ [3]✓ [4]✓ | 4263 | 1215 |
| q14 | Vue 内置的 Transition 组件除了给单个元素做淡入淡出，还能覆盖哪些过渡场景？ | False | True | vue-api/built-in-components.md,vue-guide/built-ins/transition.md | [1]✓ [2]✗ [4]✓ [5]✓ | 19937 | 1544 |
| q15 | 想让元素在显示和隐藏时带上过渡动画，Vue 里应该用哪个内置组件把它包起来？ | False | True | vue-guide/built-ins/transition.md | [1]✓ [4]✓ | 2896 | 998 |
| q16 | 用 Vue 的 Transition 组件时，两个组件相互切换也能加过渡效果吗？ | False | True | vue-api/built-in-components.md,vue-guide/built-ins/transition.md,vue-guide/essentials/component-basics.md | [1]✓ [2]✓ [4]✓ [5]✓ | 8965 | 1427 |
| q17 | 我能不能把自定义的 Person 类直接当作 prop 的类型？Vue 判断传入值是否属于这个类时用的是什么机制？ | False | True | vue-guide/components/props.md | [1]✓ | 4193 | 1574 |
| q18 | 给组件传 title 时，直接写 title="..." 和写成 :title="..." 这两种写法有什么区别？ | False | True | vue-guide/components/props.md,vue-guide/essentials/component-basics.md | [2]✓ [5]✓ | 12120 | 1431 |
| q19 | Vue 里注册组件时为什么建议用 PascalCase？如果模板里写成 kebab-case 的标签，Vue 还能识别吗？ | False | True | vue-guide/components/registration.md | [1]✓ | 10799 | 1598 |
| q20 | 局部注册相比全局注册有什么好处，尤其是在打包和依赖关系上？另外，用 `<script setup>` 的单文件组件里导入子组件后，还需要手动注册吗？ | False | True | vue-api/sfc-script-setup.md,vue-guide/components/registration.md,vue-guide/essentials/component-basics.md | [1]✓ [4]✓ [5]✗ | 5916 | 1626 |
| q21 | 父组件写作用域插槽时，怎么拿到子组件传过来的数据？ | False | True | vue-api/component-instance.md,vue-guide/components/slots.md,vue-guide/extras/render-function.md | [1]✓ [2]✓ [3]✓ [4]✗ [5]✓ | 30622 | 1911 |
| q22 | 给像 FancyButton 这样的组件加上插槽之后，它到底灵活在哪儿？能同时满足哪两方面的需求？ | False | True | vue-guide/components/slots.md,vue-guide/essentials/component-basics.md | [1]✓ [4]✓ | 9972 | 1706 |
| q23 | 为什么我在模板表达式里访问不到自己挂在 window 上的属性？如果想让它能在所有模板里用，该怎么加？ | False | True | vue-guide/essentials/template-syntax.md | [1]✓ | 3728 | 1269 |
| q24 | React Hooks 和 Vue 组合式 API 都能组织逻辑，但 React Hooks 因为组件每次更新都会重新执行，具体会带来哪些开发上的坑？ | False | True | vue-guide/extras/composition-api-faq.md | [2]✓ | 16409 | 1705 |
| q25 | 如果前端交互很多、状态逻辑也复杂，而且希望切换页面时不用重新加载，Vue 适合做成哪种应用？这种应用后端一般怎么配合，Vue 的工具链又能覆盖哪些开发环节？ | False | True | vue-guide/best-practices/performance.md,vue-guide/extras/ways-of-using-vue.md,vue-guide/scaling-up/ssr.md | [1]✓ [2]✓ [3]✓ [5]✓ | 9480 | 1882 |
| q26 | 纯客户端 SPA 在首屏和 SEO 上有什么毛病？Vue 的服务端渲染是怎么处理的，客户端拿到服务端返回的 HTML 后还会做什么？ | False | True | vue-guide/extras/ways-of-using-vue.md,vue-guide/scaling-up/ssr.md | [1]✓ [3]✓ [4]✓ | 12401 | 1484 |
| q27 | 除了做网页，Vue 还能用来开发桌面端、移动端或者终端里的应用吗？分别有哪些推荐的工具？ | False | True | vue-guide/extras/ways-of-using-vue.md | [1]✓ | 11221 | 3178 |
| q28 | Vue 自定义元素第一次挂到页面上时，组件实例挂在哪？如果后来把它从 DOM 里挪走，Vue 会马上销毁还是先等一会儿再判断？ | False | True | vue-guide/extras/web-components.md | [1]✓ | 6338 | 1142 |
| q29 | Vue 靠什么机制自动更新页面？如果 JS 里的数据变了，DOM 是手动改还是它自己变？ | False | True | vue-guide/essentials/reactivity-fundamentals.md,vue-guide/extras/reactivity-in-depth.md,vue-guide/extras/rendering-mechanism.md | [1]✓ [3]✓ [4]✓ [5]✓ | 16353 | 1490 |
| q30 | Vue 3 里为什么不再推荐用 mixin 了？跟组合式函数相比，mixin 主要有哪些问题？ | False | True | vue-guide/extras/composition-api-faq.md,vue-guide/reusability/composables.md | [1]✓ [2]✓ | 10129 | 1669 |
| q31 | 在组合式函数里做副作用，比如加 DOM 事件监听或请求数据，SSR 场景下应该放在哪个生命周期里执行？用完后又该在什么时候清理？ | False | True | vue-api/composition-api-lifecycle.md,vue-guide/reusability/composables.md | [1]✓ [3]✓ | 9512 | 1410 |
| q32 | 在单页应用里点链接时，为什么页面不会整个刷新？客户端路由又是靠什么浏览器机制来切换视图的？ | False | True | vue-guide/scaling-up/routing.md | [1]✓ | 9323 | 1459 |
| q33 | 用单文件组件写 Vue 项目到底有哪些好处？听说还得配构建工具，那什么情况下不太适合用呢？ | False | True | vue-guide/scaling-up/sfc.md | [1]✓ | 14488 | 1755 |
| q34 | 做 Vue 组件测试时，Vitest 和 Cypress 组件测试的主要区别是什么？为什么 Cypress 会慢很多？ | False | True | vue-guide/scaling-up/testing.md | [1]✓ | 7490 | 1862 |
| q35 | 端到端测试一般能抓到哪些单元测试或组件测试不容易发现的问题？它运行时会直接引入 Vue 应用的代码吗？ | False | True | vue-guide/scaling-up/testing.md | [1]✓ | 4284 | 1150 |
| q36 | Vue 3 项目用 TypeScript 时，编辑器里模板表达式和组件 props 的自动补全、类型校验靠什么？命令行又用什么工具做类型检查并生成单文件组件的 d.ts？ | False | True | vue-guide/scaling-up/tooling.md,vue-guide/typescript/overview.md | [1]✓ [3]✓ | 11123 | 1602 |
| q37 | Vue 项目做端到端测试时官方推荐哪个工具？它也能用来测单文件组件吗？ | False | True | vue-guide/scaling-up/tooling.md | [3]✓ | 6335 | 1617 |
| q38 | 用 Vite 搭 Vue 3 + TypeScript 项目时，开发服务器会不会顺便帮我做类型检查？如果想在命令行检查 .vue 文件的类型，该用什么工具？ | False | True | vue-guide/scaling-up/tooling.md,vue-guide/typescript/overview.md | [1]✓ [3]✓ | 3505 | 1452 |
| n01 | Vue 3 官方付费技术支持的年费是多少？ | True | None | - | - | 1537 | 1137 |
| n02 | Vue 核心团队目前有多少人，分别负责哪部分？ | True | None | - | - | 3418 | 1453 |
| n03 | Vue 3 在 IE11 上的官方兼容补丁在哪里下载？ | True | None | - | - | 2521 | 1307 |
| n04 | Vue 3 的 2027 年路线图里规划了哪些新特性？ | True | None | - | - | 3861 | 1524 |
| n05 | Vue 官方招聘前端工程师的面试流程是怎样的？ | True | None | - | - | 2695 | 1431 |
| n06 | 想商用 Vue 的商标，授权怎么申请、要多少钱？ | True | None | - | - | 1326 | 1389 |
| n07 | Vue 3 对国内某云厂商的赞助金额是多少？ | True | None | - | - | 2505 | 1080 |
| n08 | Vue 3 是否提供官方 SLA 可用性承诺？ | True | None | - | - | 3706 | 1305 |
| n09 | 用 Vue 3 做后台管理系统，应该选 Element Plus 还是 Ant Design Vue？ | True | None | - | - | 2058 | 1710 |
| n10 | Vue 3 官方文档中文翻译的稿费标准是多少？ | True | None | - | - | 1998 | 1106 |
| n11 | Vue 3 源码里 reactivity 模块的作者是谁，一共多少行代码？ | True | None | - | - | 2616 | 1398 |
| n12 | 我们公司内部的前端代码规范应该怎么制定？ | False | None | vue-guide/best-practices/accessibility.md,vue-guide/scaling-up/sfc.md,vue-guide/scaling-up/ssr.md,vue-guide/scaling-up/testing.md,vue-guide/scaling-up/tooling.md | - | 17756 | 1608 |
| n13 | 用 Vue 3 开发的项目如何申请软件著作权？ | True | None | - | - | 2220 | 1358 |
| n14 | 我司使用 Vue 3 需要向法务提交哪些合规材料？ | True | None | - | - | 1903 | 1145 |
| n15 | 我今天下午的构建一直报错，是 Vue 的 bug 吗？ | True | None | - | - | 2671 | 1343 |
| q39 | 我想给整个应用统一设置模板编译选项，在浏览器里编译模板时该改哪个配置？如果项目用的是 Vite 的仅运行时版本，这些选项又要从哪里传给编译器？ | False | True | vue-api/application.md | [1]✓ | 6699 | 1538 |
| q40 | 用 v-bind 时，如果我想明确指定按 DOM property 或 DOM attribute 来绑定，应该分别加哪个修饰符？ | False | True | vue-api/built-in-directives.md | [1]✓ | 5050 | 1463 |
| q41 | 在 <script setup> 里可以只靠 TypeScript 类型来声明 props 和 emits 吗？3.3 以后 emit 的事件类型有没有更简洁的写法？ | False | True | vue-api/sfc-script-setup.md,vue-guide/typescript/composition-api.md | [1]✓ [2]✓ | 7498 | 1598 |
| q42 | 做无障碍测试时，文档里列出的屏幕助读器有哪几个？ | False | True | vue-guide/best-practices/accessibility.md | [1]✓ | 4907 | 1817 |
| q43 | 嵌套使用 Suspense 时，内层的那个要是不加 suspensible，外层会把它当成什么？加上之后又有什么不同？ | False | True | vue-guide/built-ins/suspense.md | [1]✓ | 10661 | 1340 |
| q44 | 用 TransitionGroup 做列表过渡时，每个子项是不是都得有独一无二的 key？那些过渡的 CSS class 到底是加在子项上还是外层容器上？ | False | True | vue-api/built-in-components.md,vue-guide/built-ins/transition-group.md | [1]✓ [2]✓ | 3389 | 1162 |
| q45 | Transition 组件做 CSS 过渡的时候，能不能不用默认的 class 名，自己指定过渡所用的 class？ | False | True | vue-api/built-in-components.md,vue-guide/built-ins/transition.md | [1]✓ [2]✓ | 10095 | 1353 |
| q46 | Vue 的 Transition 除了用 CSS 控制过渡，还能通过什么方式介入过渡过程？ | False | True | vue-guide/built-ins/transition.md | [2]✓ [3]✓ | 12372 | 1445 |
| q47 | 卡片组件里我想只在真的传了内容时才渲染对应的包裹 div，比如 header、footer 或默认内容没传就不显示那块样式容器，该怎么判断？ | False | True | vue-guide/components/slots.md | [1]✓ | 14201 | 1377 |
| q48 | 我想让插槽名在运行时根据变量变化，v-slot 支持这种动态写法吗？缩写形式又该怎么写？ | False | True | vue-api/built-in-directives.md,vue-guide/components/slots.md | [1]✓ [2]✓ | 10835 | 1301 |
| q49 | 无渲染组件这种方式有什么不足？在什么情况下作用域插槽仍然值得用？ | False | True | vue-guide/best-practices/performance.md,vue-guide/components/slots.md,vue-guide/reusability/composables.md | [1]✓ [2]✓ [3]✓ [4]✓ | 13034 | 1632 |
| q50 | 如果我只写一个 v-else，前面没有 v-if 或 v-else-if，它还能正常生效吗？ | False | True | vue-api/built-in-directives.md,vue-guide/essentials/conditional.md | [1]✓ [4]✓ | 4686 | 1230 |
| q51 | 用 v-model 绑定复选框组或者多选下拉框的时候，保存选中结果的响应式变量一般要初始化成什么类型？下拉选项的列表数据又该怎么组织？ | False | True | vue-guide/essentials/forms.md | [1]✓ [2]✓ | 21050 | 1752 |
| q52 | 用选项式 API 写生命周期钩子的时候，为什么不能写成箭头函数？ | False | True | vue-api/composition-api-lifecycle.md,vue-guide/essentials/lifecycle.md | [1]✓ [2]✗ | 9481 | 955 |
| q53 | 在 Vue 组件里写 methods 时，为什么不能用箭头函数？如果用普通函数，方法里的 this 会指向哪里？ | False | True | vue-api/options-state.md,vue-guide/essentials/reactivity-fundamentals.md | [1]✓ [2]✓ | 9636 | 1615 |
| q54 | watchEffect 跟普通的 watch 相比，什么时候用它更划算？它是不是一上来就会跑一次？ | False | True | vue-api/reactivity-core.md,vue-guide/essentials/watchers.md | [2]✓ [3]✓ [4]✓ | 12079 | 1767 |
| q55 | 选项式 API 里不是能用 mixins 复用逻辑吗？组合式 API 为什么还说这方面更好？ | False | True | vue-api/application.md,vue-api/options-composition.md,vue-guide/extras/composition-api-faq.md,vue-guide/reusability/composables.md | [2]✓ [3]✓ [4]✓ [5]✓ | 21041 | 1771 |
| q56 | Vue 的 ref 存取都要写 .value，那 Solid 的 signal 是怎么设计 API 的，为什么它不需要 .value？ | False | True | vue-api/reactivity-core.md,vue-guide/essentials/reactivity-fundamentals.md,vue-guide/extras/reactivity-in-depth.md | [1]✗ [2]✓ [3]✓ [4]✓ [5]✗ | 7788 | 1631 |
| q57 | 如果手里是一大块本身不会变的数据，跟外部状态系统对接时，Vue 里怎么包它才能避免深层递归转换的开销？深层改动了又该怎么手动触发更新？ | False | True | vue-guide/best-practices/performance.md,vue-guide/essentials/reactivity-fundamentals.md,vue-guide/extras/reactivity-in-depth.md | [1]✓ [2]✓ [4]✓ | 7453 | 1632 |
| q58 | Vue 3.4 之后写 TSX 时 TypeScript 认不到 Vue 的 JSX 类型了，tsconfig 里应该加什么配置才能让它用上？ | False | True | vue-guide/extras/render-function.md | [1]✓ | 16259 | 2817 |
| q59 | 用 defineCustomElement 做自定义元素时，如果 props 里把某个字段声明成 Boolean 或 Number，然后在 HTML 标签上直接写成 attribute（比如 selected、index="1"），Vue 会自动把值转成对应类型吗？转完分别是什么值？ | False | True | vue-guide/components/props.md,vue-guide/extras/web-components.md | [1]✓ [2]✓ [5]✓ | 8833 | 1714 |
| q60 | 我打算在不用构建工具的低复杂度项目里用 Vue，官方更推荐选项式还是组合式 API？那要是做完整单页应用又该选哪个？ | False | True | vue-guide/extras/composition-api-faq.md,vue-guide/introduction.md | [1]✓ [2]✓ | 8292 | 1535 |
| q61 | 我在搭 Vue 项目，如果暂时用不到服务端渲染，是直接上 Nuxt 这类框架好，还是用 Vite 更合适？ | False | True | vue-guide/extras/ways-of-using-vue.md,vue-guide/quick-start.md,vue-guide/scaling-up/tooling.md | [1]✓ [2]✗ [3]✓ [4]✓ | 7122 | 1676 |
| q62 | Vue 里的组合式函数跟 lodash 那种普通工具函数有啥不一样？ | False | True | vue-api/reactivity-utilities.md,vue-guide/extras/composition-api-faq.md,vue-guide/reusability/composables.md | [1]✓ [3]✓ [5]✓ | 14701 | 1334 |
| q63 | 在选项式 API 的组件里用 useMouse、useFetch 这类组合式函数时，应该在哪里调用？它们返回的 x、y、data 这些怎么才能让 mounted 里的 this 访问到？ | False | True | vue-api/composition-api-setup.md,vue-guide/reusability/composables.md | [1]✓ [5]✓ | 5403 | 1698 |
| q64 | 鼠标跟踪器那个示例里，怎么把组件中的核心逻辑抽出去，让它以后能在别的组件里复用？ | False | True | vue-guide/components/slots.md,vue-guide/extras/composition-api-faq.md,vue-guide/extras/web-components.md,vue-guide/reusability/composables.md | [2]✓ [3]✓ [4]✓ [5]✗ | 22615 | 2012 |
| q65 | 用 Vue 做单页应用时，官方推荐使用哪个路由库？ | False | True | vue-guide/scaling-up/routing.md | [1]✓ | 3005 | 1604 |
| q66 | 做 SSR 时，要让客户端入口在浏览器里正常加载并执行，server.js 和 HTML 外壳里分别需要加什么？ | False | True | vue-guide/scaling-up/ssr.md | [1]✓ | 6167 | 1660 |
| q67 | 写 SSR 应用时，为什么在 setup 根作用域里用 setInterval 这类定时器会有问题？这种带副作用的代码应该挪到哪个生命周期钩子里？ | False | True | vue-api/composition-api-lifecycle.md,vue-guide/reusability/composables.md,vue-guide/scaling-up/ssr.md | [1]✓ [3]✓ [4]✓ | 7678 | 1321 |
| q68 | 写 SSR 应用时，如果代码里要用到 window 或 document 这类浏览器才有的东西，有哪些推荐做法避免在 Node.js 端报错？ | False | True | vue-guide/scaling-up/ssr.md | [1]✓ [2]✗ | 10071 | 1683 |
| q69 | 如果我的页面数据对每个用户都一样，构建时就能确定，那用预渲染是不是比每次都服务端渲染更划算？它有什么限制？ | False | True | vue-guide/scaling-up/ssr.md | [1]✓ | 8037 | 1921 |
| q70 | 好几个组件都要读写同一份状态时，为什么文档建议把共享状态抽出来放到全局单例里管理，而不是靠 props 一层层往下传？ | False | True | vue-guide/scaling-up/state-management.md | [1]✓ | 8706 | 1696 |
| q71 | 新项目该用 Pinia 还是 Vuex？为什么官方现在推荐 Pinia 而不是 Vuex？ | False | True | vue-guide/scaling-up/state-management.md | [1]✓ | 10553 | 1760 |
| q72 | Playwright 和 Cypress 这两个端到端测试方案在浏览器支持上有什么不同？ | False | True | vue-guide/scaling-up/testing.md | [1]✓ | 9378 | 1388 |
| q73 | 做 Vue 的 E2E 测试时，Nightwatch 和 WebdriverIO 各自基于什么技术？Nightwatch 在浏览器支持范围上有什么特点，速度上又怎么样？ | False | True | vue-guide/scaling-up/testing.md | [1]✓ | 3995 | 1350 |
| q74 | 给 Vue 组件写测试时，应该重点验证哪些内容？需不需要把子组件 mock 掉？ | False | True | vue-guide/scaling-up/testing.md | [1]✓ | 12451 | 1523 |
| q75 | Vue 的浏览器开发者插件能帮我做哪些调试工作？ | False | True | vue-api/compile-time-flags.md,vue-guide/extras/reactivity-in-depth.md,vue-guide/scaling-up/tooling.md | [1]✓ [2]✓ [3]✓ [4]✓ | 14780 | 1266 |
| q76 | 我用 declare module 'vue' 给 ComponentCustomProperties 加了个 $translate，结果原来 Vue 的类型全被顶掉了，这是为什么？ | False | True | vue-guide/typescript/options-api.md | [4]✓ | 8005 | 1475 |
| q77 | 在 VS Code 里写 Vue 3 单文件组件想要有 TypeScript 支持，应该装哪个扩展？以前装过 Vetur 的话需要注意什么？ | False | True | vue-guide/scaling-up/tooling.md,vue-guide/typescript/overview.md | [1]✓ [2]✓ | 7269 | 1728 |
| n16 | Vue 3 官方周边商店的 T 恤多少钱一件？ | True | None | - | - | 1638 | 1077 |
| n17 | Vue 核心团队在哪个城市办公？ | True | None | - | - | 4901 | 1416 |
| n18 | Vue 3 的官方微博账号是什么？ | True | None | - | - | 2014 | 1292 |
| n19 | Vue 3 是否有面向企业的官方认证考试？考试费用多少？ | True | None | - | - | 1352 | 1071 |
| n20 | Vue 3 的漏洞赏金计划单笔奖金上限是多少？ | True | None | - | - | 1683 | 1083 |
| n21 | VueConf 2026 的门票价格和报名入口在哪里？ | True | None | - | - | 1305 | 1170 |
| n22 | Vue 3 官方合作伙伴计划的申请条件是什么？ | True | None | - | - | 1765 | 941 |
| n23 | Vue 3 的季度财报在哪里可以下载？ | True | None | - | - | 1849 | 1071 |
| n24 | 我们公司想采购 Vue 3 的商业授权，合同模板由谁提供？ | True | None | - | - | 2553 | 1161 |
| n25 | Vue 3 官方文档的排版用的是哪套设计规范？ | True | None | - | - | 2991 | 1458 |
| n26 | Vue 3 核心团队下一次线上答疑的时间是什么时候？ | True | None | - | - | 2252 | 849 |
| n27 | Vue 3 的 Discord 服务器目前有多少成员？ | True | None | - | - | 5551 | 1310 |
| n28 | 用 Vue 3 开发的项目能申请政府的高新技术补贴吗？ | True | None | - | - | 3130 | 1098 |
| n29 | Vue 3 的官方培训讲师认证怎么报名？ | True | None | - | - | 1827 | 1026 |
| n30 | Vue 3 社区贡献者排行榜上目前第一名是谁？ | True | None | - | - | 1646 | 1091 |