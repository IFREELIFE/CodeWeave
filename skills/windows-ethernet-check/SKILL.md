---
name: windows-ethernet-check
description: 在 Windows 上只读排查以太网未识别、协商速率异常、网口间歇断连。适用于热点与有线并用时单独验通有线，或比较直连、墙口和维修后复测。纯 Wi-Fi 信号问题无需触发。
---

# Windows 有线网络复测

保留用户当前联网方式。根据上下文确认这次网线两端接在哪里。每次用户换线后重新取样，电脑无法仅凭地址区分墙口和直连。

## 只读取样

优先按物理网卡的接口索引或准确名称取样，排除虚拟网卡与同名过滤器。CIM 不可用时可用下列 PowerShell 片段，按实际情况替换接口名。只在会话内比较结果。

```powershell
$nic = [System.Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces() |
    Where-Object { $_.Name -eq '以太网' }
if (@($nic).Count -ne 1) { throw '请先核对有线网卡名称' }
$ip = $nic.GetIPProperties()
$stat = $nic.GetIPStatistics()
[pscustomobject]@{
    Time = Get-Date
    Index = $ip.GetIPv4Properties().Index
    State = $nic.OperationalStatus
    Mbps = if ($nic.OperationalStatus -eq 'Up') { $nic.Speed / 1e6 }
    IPv4 = ($ip.UnicastAddresses | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' }).Address.IPAddressToString
    Gateways = $ip.GatewayAddresses.Address.IPAddressToString
    DHCP = $ip.GetIPv4Properties().IsDhcpEnabled
    Rx = $stat.BytesReceived
    Tx = $stat.BytesSent
} | Format-List
route.exe print -4 | Select-String '^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+'
route.exe print -6 | Select-String '\s::/0\s'
```

- 断开时忽略旧地址和速率。刚插线时等地址分配稳定再判断。计数器是累计值，比较同一连接内的增量，空闲时零接收不能证明断线。
- 启用 DHCP 却只有 IPv4 链路本地地址时核对网关、IPv6 和默认路由。没有可用出口时，热点下打开网页不能验证有线，先排查地址分配与链路。
- 有可用路由且需要确认外网时，对允许访问的公开网页用 curl.exe -4 --interface 绑定有线 IPv4，绕开代理并限制超时，核对 local_ip 和 HTTP 状态。区分链路速率与实测吞吐量。

## 定位和验收

固定电脑、短网线和对端端口，依次比较原路径、绕过可疑段直连、恢复原路径。只在需要时让用户操作已确认的端口，避免影响其他设备。对比速率、地址分配和可达性。若问题随路径复现，指出新增的线段和两端接头，不能凭亮灯或照片判定具体断点。先测八芯通断、线序和线对，再决定维修部位。修复后在原路径上验证稳定协商、正常获址和有线访问。
