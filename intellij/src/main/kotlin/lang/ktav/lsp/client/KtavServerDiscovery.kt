package lang.ktav.lsp.client

import lang.ktav.lsp.settings.KtavSettings
import com.intellij.ide.plugins.cl.PluginAwareClassLoader
import com.intellij.openapi.diagnostic.Logger
import com.intellij.openapi.util.SystemInfo
import java.nio.file.Files
import java.nio.file.Path

/**
 * Resolves the command line used to launch the `ktav-lsp` server.
 *
 * Discovery order:
 *   1. Explicit override from [KtavSettings] (`serverPath`).
 *   2. Bundled binary inside the plugin distribution.
 *   3. Bare `ktav-lsp` — let the OS locate it via PATH.
 */
object KtavServerDiscovery {

    private val log = Logger.getInstance(KtavServerDiscovery::class.java)

    private const val PLUGIN_ID = "lang.ktav"
    private const val BINARY_BASENAME = "ktav-lsp"

    fun resolve(correlationId: String? = null): List<String> {
        log.info("[Ktav Discovery] Starting binary resolution${correlationId?.let { " (client=$it)" } ?: ""}")
        return resolveWith(correlationId) { KtavSettings.getInstance().state.serverPath }
    }

    internal fun resolveWith(correlationId: String? = null, serverPathSupplier: () -> String): List<String> {
        // Per-session correlation suffix so CI smoke can tie discovery,
        // initialize and publishDiagnostics logs to one client session.
        val clientSuffix = correlationId?.let { " (client=$it)" } ?: ""
        val configured = serverPathSupplier()
        log.info("[Ktav Discovery] Configured path from settings: '$configured'$clientSuffix")

        val serverCommand = configuredPath(configured)?.let { path ->
            log.info("[Ktav Discovery] Using configured path: $path$clientSuffix")
            path.toString()
        } ?: bundledPath(correlationId)?.let { path ->
            log.info("[Ktav Discovery] Using bundled path: $path$clientSuffix")
            path.toString()
        } ?: run {
            log.warn("[Ktav Discovery] No bundled binary found, falling back to PATH lookup: '$BINARY_BASENAME'$clientSuffix")
            BINARY_BASENAME
        }
        // Single, unified final record so CI smoke can correlate the exact
        // selected server command with the client session for every source.
        log.info("[Ktav Discovery] Resolved server command: $serverCommand$clientSuffix")
        return listOf(serverCommand)
    }

    private fun configuredPath(raw: String): Path? {
        val trimmed = raw.trim()
        if (trimmed.isEmpty()) {
            log.info("[Ktav Discovery] No configured path set")
            return null
        }
        val p = runCatching { Path.of(trimmed) }.getOrNull() ?: run {
            log.warn("[Ktav Discovery] Configured path invalid: '$trimmed'")
            return null
        }
        return if (Files.isRegularFile(p)) {
            log.info("[Ktav Discovery] Configured path is valid file: $p")
            p
        } else {
            log.warn("[Ktav Discovery] Configured path is not a regular file: $p")
            null
        }
    }

    private fun bundledPath(correlationId: String?): Path? {
        val clientSuffix = correlationId?.let { " (client=$it)" } ?: ""
        log.info("[Ktav Discovery] Looking for plugin: $PLUGIN_ID$clientSuffix")

        // Resolve our own plugin descriptor from the class loader that loaded
        // this class — avoids the now-internal PluginManagerCore.getPlugin(id).
        val descriptor = (KtavServerDiscovery::class.java.classLoader as? PluginAwareClassLoader)
            ?.pluginDescriptor

        if (descriptor == null) {
            log.warn("[Ktav Discovery] Plugin descriptor not available from class loader$clientSuffix")
            return null
        }

        val root: Path? = descriptor.pluginPath
        if (root == null) {
            log.warn("[Ktav Discovery] Plugin has no pluginPath$clientSuffix")
            return null
        }
        log.info("[Ktav Discovery] Plugin root: $root$clientSuffix")

        val osName = SystemInfo.OS_NAME
        val osArch = SystemInfo.OS_ARCH
        log.info("[Ktav Discovery] OS_NAME='$osName', OS_ARCH='$osArch'$clientSuffix")

        val triple = platformTriple(osName, osArch)
        if (triple == null) {
            log.warn("[Ktav Discovery] Unsupported platform: $osName/$osArch$clientSuffix")
            return null
        }
        log.info("[Ktav Discovery] Platform triple: $triple$clientSuffix")

        val name = BINARY_BASENAME + exeSuffix()
        log.info("[Ktav Discovery] Binary name: $name$clientSuffix")

        val candidates = listOf(
            root.resolve("bin").resolve(triple).resolve(name),
            root.resolve("lib").resolve("bin").resolve(triple).resolve(name),
        )

        for (c in candidates) {
            val exists = Files.isRegularFile(c)
            log.info("[Ktav Discovery] Candidate: $c → exists=$exists$clientSuffix")
            if (exists) return c
        }

        log.warn("[Ktav Discovery] No bundled binary at any candidate path$clientSuffix")
        return null
    }

    internal fun platformTriple(osName: String, osArch: String): String? {
        val osLower = osName.lowercase()
        val os = when {
            osLower.contains("windows") -> "win32"
            osLower.contains("mac") || osLower.contains("darwin") -> "darwin"
            osLower.contains("linux") -> "linux"
            else -> return null
        }
        val arch = when (osArch.lowercase()) {
            "amd64", "x86_64" -> "x64"
            "aarch64", "arm64" -> "arm64"
            else -> return null
        }
        return "$os-$arch"
    }

    private fun exeSuffix(): String = if (SystemInfo.isWindows) ".exe" else ""
}
