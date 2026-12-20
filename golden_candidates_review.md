# 金标候选审核表

共 60 条：正样本 45 条，负样本 15 条。

审核要点：
1. 答案是否真的只靠该片段就能得出（看「片段摘录」列）；
2. 问题措辞是否过于贴近原文（贴近的要改写，否则召回率虚高）；
3. 负样本是否确实无答案。
4. 审核通过后：去掉 `_` 开头的字段，**追加**到 `golden.jsonl`（不要覆盖已有条目），再跑 `python main.py eval`。

| id | 问题 | 来源 | 章节 | 关键词 | 片段摘录 |
|---|---|---|---|---|---|
| p01 | 我想给整个应用统一设置模板编译选项，在浏览器里编译模板时该改哪个配置？如果项目用的是 Vite 的仅运行时版本，这些选项又要从哪里传给编译器？ | vue-api/application.md | 应用实例 API > app.config.compilerOptions | app.config.compilerOptions、完整构建版本、@vitejs/plugin-vue | 标题：应用实例 API > app.config.compilerOptions  配置运行时编译器的选项。设置在此对象上的值将会在浏览器内进行模板编译时使用， |
| p02 | 用 v-bind 时，如果我想明确指定按 DOM property 或 DOM attribute 来绑定，应该分别加哪个修饰符？ | vue-api/built-in-directives.md | 内置指令 > v-bind | .prop、.attr、DOM property、DOM attribute | 标题：内置指令 > v-bind  动态的绑定一个或多个 attribute，也可以是组件的 prop。  - **缩写：**   - `:` 或者 `.` ( |
| p03 | 在 <script setup> 里可以只靠 TypeScript 类型来声明 props 和 emits 吗？3.3 以后 emit 的事件类型有没有更简洁的写法？ | vue-api/sfc-script-setup.md | <script setup> > defineProps() 和 defineEmits() > 针对类型的 props/emit 声明 | defineProps、defineEmits、类型声明、具名元组 | 标题：<script setup> > defineProps() 和 defineEmits() > 针对类型的 props/emit 声明  props 和 |
| p04 | 做无障碍测试时，文档里列出的屏幕助读器有哪几个？ | vue-guide/best-practices/accessibility.md | 无障碍访问 > 资源 > 辅助技术 | 屏幕助读器、NVDA、VoiceOver、JAWS | 标题：无障碍访问 > 资源 > 辅助技术  - 屏幕助读器   - [NVDA](https://www.nvaccess.org/download/)   - |
| p05 | 嵌套使用 Suspense 时，内层的那个要是不加 suspensible，外层会把它当成什么？加上之后又有什么不同？ | vue-guide/built-ins/suspense.md | Suspense > 嵌套使用 | suspensible、同步组件、父级、回退插槽 | 标题：Suspense > 嵌套使用  如果你不设置 `suspensible` 属性，内部的 `<Suspense>` 将被父级 `<Suspense>` 视 |
| p06 | 用 TransitionGroup 做列表过渡时，每个子项是不是都得有独一无二的 key？那些过渡的 CSS class 到底是加在子项上还是外层容器上？ | vue-guide/built-ins/transition-group.md | TransitionGroup > 和 `<Transition>` 的区别 | 独一无二的 key、CSS 过渡 class、容器元素 | 标题：TransitionGroup > 和 `<Transition>` 的区别  `<TransitionGroup>` 支持和 `<Transition> |
| p07 | Transition 组件做 CSS 过渡的时候，能不能不用默认的 class 名，自己指定过渡所用的 class？ | vue-guide/built-ins/transition.md | Transition > 基于 CSS 的过渡效果 > 自定义过渡 class | 自定义过渡 class、Transition、基于 CSS 的过渡效果 | 标题：Transition > 基于 CSS 的过渡效果 > 自定义过渡 class  [在演练场中尝试一下](https://play.vuejs.org/# |
| p08 | Vue 的 Transition 除了用 CSS 控制过渡，还能通过什么方式介入过渡过程？ | vue-guide/built-ins/transition.md | Transition > JavaScript 钩子 | Transition、JavaScript、钩子 | 标题：Transition > JavaScript 钩子  [在演练场中尝试一下](https://play.vuejs.org/#eNqNVFFvmzAQ/ |
| p09 | 在 Vue 的 CSS 过渡效果里，如果过渡发生在嵌套比较深的元素上，文档是用什么概念来讲过渡时长的？ | vue-guide/built-ins/transition.md | Transition > 基于 CSS 的过渡效果 > 深层级过渡与显式过渡时长 | 深层级过渡、显式过渡时长 | 标题：Transition > 基于 CSS 的过渡效果 > 深层级过渡与显式过渡时长  [在演练场中尝试一下](https://play.vuejs.org/ |
| p10 | 如果想让同一个元素在内容切换时重新触发过渡动画，靠改哪个属性就能做到？ | vue-guide/built-ins/transition.md | Transition > 使用 Key Attribute 过渡 | Key Attribute、Transition、key | 标题：Transition > 使用 Key Attribute 过渡  [在演练场中尝试一下](https://play.vuejs.org/#eNp9U8t |
| p11 | 卡片组件里我想只在真的传了内容时才渲染对应的包裹 div，比如 header、footer 或默认内容没传就不显示那块样式容器，该怎么判断？ | vue-guide/components/slots.md | 插槽 Slots > 条件插槽 | $slots、v-if、default、slot | 标题：插槽 Slots > 条件插槽  有时你需要根据内容是否被传入了插槽来渲染某些内容。  你可以结合使用 [$slots](/api/component-i |
| p12 | 我想让插槽名在运行时根据变量变化，v-slot 支持这种动态写法吗？缩写形式又该怎么写？ | vue-guide/components/slots.md | 插槽 Slots > 动态插槽名 | v-slot、动态插槽名、dynamicSlotName、# | 标题：插槽 Slots > 动态插槽名  [动态指令参数](/guide/essentials/template-syntax.md#dynamic-argum |
| p13 | 无渲染组件这种方式有什么不足？在什么情况下作用域插槽仍然值得用？ | vue-guide/components/slots.md | 插槽 Slots > 作用域插槽 > 无渲染组件 | 无渲染组件、组合式 API、作用域插槽、组件嵌套 | 标题：插槽 Slots > 作用域插槽 > 无渲染组件  [在演练场中尝试一下](https://play.vuejs.org/#eNqVUU1rwzAM/Sv |
| p14 | Vue 里那种根据已有数据自动推导出来的属性，官方文档管它叫什么？ | vue-guide/essentials/computed.md | 计算属性 | 计算属性、Vue.js | 标题：计算属性  <div class="options-api">   <VueSchoolLink href="https://vueschool.io/l |
| p15 | 如果我只写一个 v-else，前面没有 v-if 或 v-else-if，它还能正常生效吗？ | vue-guide/essentials/conditional.md | 条件渲染 > `v-else` | v-else、v-if、v-else-if、不会被识别 | 标题：条件渲染 > `v-else`  [在演练场中尝试一下](https://play.vuejs.org/#eNpFjj0OwjAMha9iMsEAFWuV |
| p16 | Vue 3 的事件处理中，如果事件处理器写成组件里的方法而不是内联表达式，这种处理器文档里叫什么？ | vue-guide/essentials/event-handling.md | 事件处理 > 方法事件处理器 | 方法事件处理器、事件处理 | 标题：事件处理 > 方法事件处理器  [在演练场中尝试一下](https://play.vuejs.org/#eNpVj0FLxDAQhf/KMwjtXtq7d |
| p17 | 用 v-model 绑定复选框组或者多选下拉框的时候，保存选中结果的响应式变量一般要初始化成什么类型？下拉选项的列表数据又该怎么组织？ | vue-guide/essentials/forms.md | forms | checkedNames、multiSelected、ref、options | 标题：forms  --- outline: deep ---  <script setup> import { ref } from 'vue' const  |
| p18 | 用选项式 API 写生命周期钩子的时候，为什么不能写成箭头函数？ | vue-guide/essentials/lifecycle.md | 生命周期钩子 > 注册周期钩子 | this、箭头函数、组件实例 | 标题：生命周期钩子 > 注册周期钩子  还有其他一些钩子，会在实例生命周期的不同阶段被调用，最常用的是 <span class="composition-api |
| p19 | 想用 v-for 把同一个组件循环渲染出多项，并且让每项显示各自的数据，这种用法是在演示什么？ | vue-guide/essentials/list.md | 列表渲染 > 组件上使用 `v-for` | v-for、组件列表、不同数据 | 标题：列表渲染 > 组件上使用 `v-for`  这里是一个简单的 [Todo List 的例子](https://play.vuejs.org/#eNqNVE |
| p20 | 在 Vue 组件里写 methods 时，为什么不能用箭头函数？如果用普通函数，方法里的 this 会指向哪里？ | vue-guide/essentials/reactivity-fundamentals.md | 响应式基础 > 声明方法 | methods、箭头函数、this、组件实例 | 标题：响应式基础 > 声明方法  <VueSchoolLink href="https://vueschool.io/lessons/methods-in-vu |
| p21 | watchEffect 跟普通的 watch 相比，什么时候用它更划算？它是不是一上来就会跑一次？ | vue-guide/essentials/watchers.md | 侦听器 > `watchEffect()` | watchEffect、依赖、立即执行、await | 标题：侦听器 > `watchEffect()`  这个例子中，回调会立即执行，不需要指定 `immediate: true`。在执行期间，它会自动追踪 `to |
| p22 | 选项式 API 里不是能用 mixins 复用逻辑吗？组合式 API 为什么还说这方面更好？ | vue-guide/extras/composition-api-faq.md | 组合式 API 常见问答 > 为什么要有组合式 API？ > 更好的逻辑复用 | 组合函数、mixins、逻辑复用 | 标题：组合式 API 常见问答 > 为什么要有组合式 API？ > 更好的逻辑复用  组合式 API 最基本的优势是它使我们能够通过[组合函数](/guide/ |
| p23 | Vue 的 ref 存取都要写 .value，那 Solid 的 signal 是怎么设计 API 的，为什么它不需要 .value？ | vue-guide/extras/reactivity-in-depth.md | 深入响应式系统 > 与信号 (signal) 的联系 > API 设计权衡 > Solid Signals | getter、setter、.value | 标题：深入响应式系统 > 与信号 (signal) 的联系 > API 设计权衡 > Solid Signals  [在演练场中尝试一下](https://pl |
| p24 | 如果手里是一大块本身不会变的数据，跟外部状态系统对接时，Vue 里怎么包它才能避免深层递归转换的开销？深层改动了又该怎么手动触发更新？ | vue-guide/extras/reactivity-in-depth.md | 深入响应式系统 > 与外部状态系统集成 > 不可变数据 | 不可变、shallowRef、triggerRef | 标题：深入响应式系统 > 与外部状态系统集成 > 不可变数据  [在演练场中尝试一下](https://play.vuejs.org/#eNp9VMFu2zAM |
| p25 | Vue 3.4 之后写 TSX 时 TypeScript 认不到 Vue 的 JSX 类型了，tsconfig 里应该加什么配置才能让它用上？ | vue-guide/extras/render-function.md | 渲染函数 & JSX > JSX / TSX > JSX 类型推断 | jsxImportSource、preserve、tsconfig.json | 标题：渲染函数 & JSX > JSX / TSX > JSX 类型推断  与转换类似，Vue 的 JSX 也需要不同的类型定义。  从 Vue 3.4 开始， |
| p26 | 用 defineCustomElement 做自定义元素时，如果 props 里把某个字段声明成 Boolean 或 Number，然后在 HTML 标签上直接写成 attribute（比如 selected、index="1"），Vue 会自动把值转成对应类型吗？转完分别是什么值？ | vue-guide/extras/web-components.md | Vue 与 Web Components > 使用 Vue 构建自定义元素 > defineCustomElement > Props | Boolean、Number、attribute、selected | 标题：Vue 与 Web Components > 使用 Vue 构建自定义元素 > defineCustomElement > Props  - 所有使用 ` |
| p27 | Vue 里 Composition API 中文叫啥？ | vue-guide/introduction.md | 简介 > API 风格 > 组合式 API (Composition API) | 组合式 API、Composition API | 标题：简介 > API 风格 > 组合式 API (Composition API)  [在演练场中尝试一下](https://play.vuejs.org/# |
| p28 | 我打算在不用构建工具的低复杂度项目里用 Vue，官方更推荐选项式还是组合式 API？那要是做完整单页应用又该选哪个？ | vue-guide/introduction.md | 简介 > API 风格 > 该选哪一个？ | 选项式 API、组合式 API、构建工具、单页应用 | 标题：简介 > API 风格 > 该选哪一个？  两种 API 风格都能够覆盖大部分的应用场景。它们只是同一个底层系统所提供的两套不同的接口。实际上，选项式 A |
| p29 | 我在搭 Vue 项目，如果暂时用不到服务端渲染，是直接上 Nuxt 这类框架好，还是用 Vite 更合适？ | vue-guide/quick-start.md | 快速上手 > 框架 | SSR、Vite、框架 | 标题：快速上手 > 框架  有一些 Vue 框架开箱即用地支持 [SSR](/guide/scaling-up/ssr) 及其他功能：  - [Nuxt](ht |
| p30 | Vue 里的组合式函数跟 lodash 那种普通工具函数有啥不一样？ | vue-guide/reusability/composables.md | 组合式函数 > 什么是“组合式函数”？ | 组合式函数、有状态逻辑、无状态逻辑 | 标题：组合式函数 > 什么是“组合式函数”？  在 Vue 应用的概念中，“组合式函数”(Composables) 是一个利用 Vue 的组合式 API 来封装 |
| p31 | 在选项式 API 的组件里用 useMouse、useFetch 这类组合式函数时，应该在哪里调用？它们返回的 x、y、data 这些怎么才能让 mounted 里的 this 访问到？ | vue-guide/reusability/composables.md | 组合式函数 > 在选项式 API 中使用组合式函数 | 选项式 API、setup()、this、返回 | 标题：组合式函数 > 在选项式 API 中使用组合式函数  如果你正在使用选项式 API，组合式函数必须在 `setup()` 中调用。且其返回的绑定必须在 ` |
| p32 | 鼠标跟踪器那个示例里，怎么把组件中的核心逻辑抽出去，让它以后能在别的组件里复用？ | vue-guide/reusability/composables.md | 组合式函数 > 鼠标跟踪器示例 | useMouse、组合式函数、返回、嵌套 | 标题：组合式函数 > 鼠标跟踪器示例  [在演练场中尝试一下](https://play.vuejs.org/#eNqNkj1rwzAQhv/KocUOGKVz |
| p33 | 用 Vue 做单页应用时，官方推荐使用哪个路由库？ | vue-guide/scaling-up/routing.md | 路由 > 官方路由 | 单页面应用、Vue Router、官方 | 标题：路由 > 官方路由  <!-- TODO update links --> <div>   <VueSchoolLink href="https://vu |
| p34 | 做 SSR 时，要让客户端入口在浏览器里正常加载并执行，server.js 和 HTML 外壳里分别需要加什么？ | vue-guide/scaling-up/ssr.md | 服务端渲染 (SSR) > 基础教程 > 代码结构 | express.static、client.js、Import Map | 标题：服务端渲染 (SSR) > 基础教程 > 代码结构  此外，为了在浏览器中加载客户端文件，我们还需要：  1. 在 `server.js` 中添加 `se |
| p35 | 写 SSR 应用时，为什么在 setup 根作用域里用 setInterval 这类定时器会有问题？这种带副作用的代码应该挪到哪个生命周期钩子里？ | vue-guide/scaling-up/ssr.md | 服务端渲染 (SSR) > 书写 SSR 友好的代码 > 组件生命周期钩子 | setInterval、SSR、onMounted | 标题：服务端渲染 (SSR) > 书写 SSR 友好的代码 > 组件生命周期钩子  你应该避免在 <span class="options-api">`befo |
| p36 | 写 SSR 应用时，如果代码里要用到 window 或 document 这类浏览器才有的东西，有哪些推荐做法避免在 Node.js 端报错？ | vue-guide/scaling-up/ssr.md | 服务端渲染 (SSR) > 书写 SSR 友好的代码 > 访问平台特有 API | window、document、onMounted | 标题：服务端渲染 (SSR) > 书写 SSR 友好的代码 > 访问平台特有 API  通用代码不能访问平台特有的 API，如果你的代码直接使用了浏览器特有的全 |
| p37 | 如果我的页面数据对每个用户都一样，构建时就能确定，那用预渲染是不是比每次都服务端渲染更划算？它有什么限制？ | vue-guide/scaling-up/ssr.md | 服务端渲染 (SSR) > 总览 > SSR vs. SSG | SSG、预渲染、静态 HTML、重新部署 | 标题：服务端渲染 (SSR) > 总览 > SSR vs. SSG  **静态站点生成** (Static-Site Generation，缩写为 SSG)，也 |
| p38 | 好几个组件都要读写同一份状态时，为什么文档建议把共享状态抽出来放到全局单例里管理，而不是靠 props 一层层往下传？ | vue-guide/scaling-up/state-management.md | 状态管理 > 什么是状态管理？ | 共享状态、全局单例、props、Prop 逐级透传 | 标题：状态管理 > 什么是状态管理？  <p style="text-align: center">   <img alt="state flow diagra |
| p39 | 新项目该用 Pinia 还是 Vuex？为什么官方现在推荐 Pinia 而不是 Vuex？ | vue-guide/scaling-up/state-management.md | 状态管理 > Pinia | Pinia、Vuex、维护模式、类型推导 | 标题：状态管理 > Pinia  虽然我们的手动状态管理解决方案在简单的场景中已经足够了，但是在大规模的生产应用中还有很多其他事项需要考虑：  - 更强的团队协 |
| p40 | Playwright 和 Cypress 这两个端到端测试方案在浏览器支持上有什么不同？ | vue-guide/scaling-up/testing.md | 测试 > 端到端 (E2E) 测试 > 推荐方案 | Playwright、Cypress、WebKit、Firefox | 标题：测试 > 端到端 (E2E) 测试 > 推荐方案  - [Playwright](https://playwright.dev/) 是一个非常好的端到端测 |
| p41 | 做 Vue 的 E2E 测试时，Nightwatch 和 WebdriverIO 各自基于什么技术？Nightwatch 在浏览器支持范围上有什么特点，速度上又怎么样？ | vue-guide/scaling-up/testing.md | 测试 > 端到端 (E2E) 测试 > 其他选项 | Nightwatch、Selenium WebDriver、WebdriverIO、原生移动测试 | 标题：测试 > 端到端 (E2E) 测试 > 其他选项  - [Nightwatch](https://nightwatchjs.org/) 是一个基于 [Se |
| p42 | 给 Vue 组件写测试时，应该重点验证哪些内容？需不需要把子组件 mock 掉？ | vue-guide/scaling-up/testing.md | 测试 > 组件测试 | prop、事件、子组件、公开接口 | 标题：测试 > 组件测试  在 Vue 应用中，主要用组件来构建用户界面。因此，当验证应用的行为时，组件是一个很自然的独立单元。从粒度的角度来看，组件测试位于单 |
| p43 | Vue 的浏览器开发者插件能帮我做哪些调试工作？ | vue-guide/scaling-up/tooling.md | 工具链 > 浏览器开发者插件 | 组件树、组件状态、性能分析 | 标题：工具链 > 浏览器开发者插件  Vue 的浏览器开发者插件使我们可以浏览一个 Vue 应用的组件树，查看各个组件的状态，追踪状态管理的事件，还可以进行组件 |
| p44 | 我用 declare module 'vue' 给 ComponentCustomProperties 加了个 $translate，结果原来 Vue 的类型全被顶掉了，这是为什么？ | vue-guide/typescript/options-api.md | TypeScript 与选项式 API > 扩展全局属性 > 类型扩展的位置 | declare module 'vue'、ComponentCustomProperties、export {} | 标题：TypeScript 与选项式 API > 扩展全局属性 > 类型扩展的位置  我们可以将这些类型扩展放在一个 `.ts` 文件，或是一个影响整个项目的  |
| p45 | 在 VS Code 里写 Vue 3 单文件组件想要有 TypeScript 支持，应该装哪个扩展？以前装过 Vetur 的话需要注意什么？ | vue-guide/typescript/overview.md | 搭配 TypeScript 使用 Vue > 项目配置 > IDE 支持 | Vue - Official、Vetur、禁用、VS Code | 标题：搭配 TypeScript 使用 Vue > 项目配置 > IDE 支持  - 强烈推荐 [Visual Studio Code](https://cod |
| n01 | Vue 3 官方周边商店的 T 恤多少钱一件？ | - | - | - | 负样本：文档中无答案 |
| n02 | Vue 核心团队在哪个城市办公？ | - | - | - | 负样本：文档中无答案 |
| n03 | Vue 3 的官方微博账号是什么？ | - | - | - | 负样本：文档中无答案 |
| n04 | Vue 3 是否有面向企业的官方认证考试？考试费用多少？ | - | - | - | 负样本：文档中无答案 |
| n05 | Vue 3 的漏洞赏金计划单笔奖金上限是多少？ | - | - | - | 负样本：文档中无答案 |
| n06 | VueConf 2026 的门票价格和报名入口在哪里？ | - | - | - | 负样本：文档中无答案 |
| n07 | Vue 3 官方合作伙伴计划的申请条件是什么？ | - | - | - | 负样本：文档中无答案 |
| n08 | Vue 3 的季度财报在哪里可以下载？ | - | - | - | 负样本：文档中无答案 |
| n09 | 我们公司想采购 Vue 3 的商业授权，合同模板由谁提供？ | - | - | - | 负样本：文档中无答案 |
| n10 | Vue 3 官方文档的排版用的是哪套设计规范？ | - | - | - | 负样本：文档中无答案 |
| n11 | Vue 3 核心团队下一次线上答疑的时间是什么时候？ | - | - | - | 负样本：文档中无答案 |
| n12 | Vue 3 的 Discord 服务器目前有多少成员？ | - | - | - | 负样本：文档中无答案 |
| n13 | 用 Vue 3 开发的项目能申请政府的高新技术补贴吗？ | - | - | - | 负样本：文档中无答案 |
| n14 | Vue 3 的官方培训讲师认证怎么报名？ | - | - | - | 负样本：文档中无答案 |
| n15 | Vue 3 社区贡献者排行榜上目前第一名是谁？ | - | - | - | 负样本：文档中无答案 |