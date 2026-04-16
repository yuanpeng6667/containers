# Odoo Studio Clone (Community)

> 目标：在社区版中提供一个“类似 Odoo Studio”的轻量级低代码能力。

## 当前能力（v1）

- 选择任意业务模型（`ir.model`）
- 动态创建自定义字段（`ir.model.fields`, `state=manual`）
- 支持字段类型：`char/text/integer/float/boolean/date/datetime/selection/many2one`
- 通过继承视图（extension view）将新字段插入目标表单视图
- 仅系统管理员可访问

## 安装

1. 将 `odoo_studio_clone` 放入 Odoo 的 addons 路径。
2. 重启 Odoo 并更新应用列表。
3. 安装应用 **Studio Clone (Community)**。

## 使用

1. 打开菜单：`Studio Clone -> Customizations`
2. 新建配置：选择目标模型
3. 在 **Create Field** 标签创建字段
4. 在 **Inject In Form** 标签选择目标 Form 视图并注入字段

## 说明

- 该插件实现的是“Studio 核心能力子集”，并不覆盖官方 Odoo Studio 全量特性（自动化、报表设计器、看板编辑器、审批流等）。
- 生产环境建议配合权限审计与变更审批流程。
