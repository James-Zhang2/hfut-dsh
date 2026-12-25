# hfut-dsh

默认通过学校 WebVPN 访问，支持本机网页版、连续对话、单次提问和会话过期后重新登录。

在终端使用合肥工业大学 AI 平台提供的 DeepSeek 模型运行 [DeepSeek Harness CLI](https://github.com/deepseek-ai/deepseek-harness)。

非官方个人项目。使用者需要自己的 HFUT 账号、WebVPN 访问权限和学校 AI 平台的 API Key。请遵守学校的使用规定。

## Windows 安装

需要 Microsoft Edge、Python 3.11 或 3.12（确保 `python` 可用）、Node.js 24.9+、[Bun](https://bun.sh/) 和 Git。在 PowerShell 中运行以下命令。已安装兼容的 npm 版 Harness 时，可以省略 Bun 和 `-WithHarness` 参数。

```powershell
git clone https://github.com/James-Zhang2/hfut-dsh.git
cd hfut-dsh
.\install.ps1 -WithHarness
$env:Path = "$env:LOCALAPPDATA\hfut-dsh;$env:Path"
dsh-hfut
```

安装器使用 Bun 安装独立的官方 Harness 0.2.2-rc.5，由 Node.js 执行。它会创建独立 Python 环境并安装 Playwright，不改变系统 PATH。新开 PowerShell 后可直接使用 `& "$env:LOCALAPPDATA\hfut-dsh\dsh-hfut.cmd"`，或将上述 PATH 设置加入个人配置。登录时会打开独立 Edge 窗口，请完成学校认证，成功后自动关闭。Windows 凭据使用当前用户配置目录的访问权限。卸载时删除 `%LOCALAPPDATA%\hfut-dsh`，按需删除 `%USERPROFILE%\.config\hfut-dsh`。

[Windows 自动测试](../../actions/workflows/windows.yml)使用真实的 Harness 和 Edge，学校响应由测试程序模拟，不使用个人凭据。

## macOS 安装

需要 macOS 图形桌面、Swift 编译器（可用 `xcode-select --install` 安装）、Python 3.9+ 和支持 `dsh headless --patch` 的 DeepSeek Harness。开发时使用的 Harness 版本为 0.2.2-rc.5。

```sh
dsh --version
git clone https://github.com/James-Zhang2/hfut-dsh.git
cd hfut-dsh
./install.sh
export PATH="$HOME/.local/bin:$PATH"
dsh-hfut
```

首次启动时在终端粘贴学校 API Key，输入不会回显。在弹出的学校页面自行完成登录和验证码。若未自动返回，点击右上角「登录后继续」。之后启动会复用仍有效的会话。

## 使用

### 启动网页版（macOS 和 Windows）

在项目目录运行以下命令。启动器会打开浏览器，只监听本机回环地址。使用期间请保持终端开启，按 Ctrl+C 停止。

```sh
dsh-hfut web
```

端口被占用时可运行 `dsh-hfut web --port 3081`。需要手动打开时可加 `--no-open`，使用终端输出的完整登录链接，不要把链接发给他人。直接打开没有登录信息的地址可能显示 401。

两个平台使用同一个转发器。为避免上游流式传输缺少 `message_stop` 导致 `STREAM_CLOSED`，转发器先获取完整的 Messages 回复，再将文本、思考块和工具参数转换为 Harness 需要的 SSE 事件。首段文字要等整次生成结束后才会显示。若上游数据残缺，转发器返回 502，不会伪造成功结束。

### 终端命令

| 命令 | 用途 |
| --- | --- |
| `dsh-hfut` | 连续对话，输入 `/new` 新建会话，`/exit` 退出 |
| `dsh-hfut "解释这个项目的目录结构"` | 单次提问 |
| `dsh-hfut --set-key` | 更换学校密钥 |
| `dsh-hfut --login` | 重新走 WebVPN 登录流程 |
| `HFUT_MODEL='DeepSeek-V4.1-Flash' dsh-hfut` | 选择学校模型列表中的确切 ID |
| `dsh-hfut --campus` | 在可信校园网内直接访问校内 HTTP 接口，密钥和对话会以明文传输 |

macOS 如需直接输入 `dsh`，可在 `~/.zshrc` 末尾添加以下函数并重开终端。安装器不会修改你的 shell 配置。

```zsh
dsh() {
  case "${1-}" in
    plugin|desktop|--profile|--version|-V|--dump-*) command dsh "$@" ;;
    *) "$HOME/.local/bin/dsh-hfut" "$@" ;;
  esac
}
```

## 工作方式与限制

启动器从 `/v1/models` 选择名称包含 DeepSeek 和 Flash 的模型，为本次运行生成临时配置。Harness 通过随机端口和一次性令牌连接本机回环服务，服务将 Messages 请求转发至学校，单次输出最多 8192 tokens。退出后本机服务随进程结束。交互模式复用 headless 会话 ID，不提供原生 TUI。学校接口或 Harness 的插件配置变化可能需要更新启动器。

- API Key 和 WebVPN Cookie 以明文保存在 `~/.config/hfut-dsh/`，macOS 目录权限 700，凭据权限 600。请勿分享该目录。可用 `HFUT_API_KEY` 临时提供密钥。
- 登录窗口使用独立的浏览器会话，不读取 Edge 的 Cookie。学校可以随时使会话失效。登录窗口仅在需要时使用，不保存学校密码。
- 对话和工具读取的项目内容可能发送给学校模型服务。请在可信目录运行，留意 Harness 的工具授权和本地会话记录。
- 找不到模型时请核实平台权限和模型 ID。遇到 401 请检查学校 API Key。遇到登录跳转请运行 `dsh-hfut --login`。

## Windows 更新

在源码目录执行 `git pull --ff-only` 并重新运行安装时使用的 PowerShell 命令（含原先选用的 `-WithHarness` 参数），然后重启原来的终端或网页服务。

## macOS 更新与卸载

更新时在源码目录执行 `git pull --ff-only && ./install.sh`。卸载时删除 `~/.local/bin/dsh-hfut` 与 `~/.local/share/hfut-dsh/`，并移除自行添加的 shell 函数。如需清除本地凭据，另行删除 `~/.config/hfut-dsh/`。这不会注销学校服务器上的会话。
