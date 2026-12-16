// SPDX-License-Identifier: MIT OR Apache-2.0
//
// Ktav IntelliJ Platform plugin — build configuration.
//
// Uses the modern `org.jetbrains.intellij.platform` Gradle plugin (the
// successor to the legacy `org.jetbrains.intellij`). The plugin pulls the
// IntelliJ Platform IDE artifacts as ordinary dependencies, instead of
// downloading a sandbox SDK lazily at task-graph time.

import java.security.MessageDigest
import java.text.SimpleDateFormat
import java.util.Date

plugins {
    id("java")
    id("org.jetbrains.kotlin.jvm") version "2.0.0"
    id("org.jetbrains.intellij.platform") version "2.2.0"
}

group = "lang.ktav"
// Version + build timestamp so users can see in IDE whether the installed
// build is fresh. Format: "0.1.5+20260507-1638". KTAV_BUILD_STAMP pins the
// stamp so every Gradle run of one release builds the same version.
version = providers.gradleProperty("pluginVersion").get() + "+" +
    (providers.environmentVariable("KTAV_BUILD_STAMP").orNull?.takeIf { it.isNotBlank() }
        ?: SimpleDateFormat("yyyyMMdd-HHmm").format(Date()))

repositories {
    mavenCentral()
    intellijPlatform {
        defaultRepositories()
    }
}

dependencies {
    intellijPlatform {
        // Target IDE: IntelliJ IDEA Community 2024.3 (build 243.x). All
        // other JetBrains IDEs that share the platform (RustRover, GoLand,
        // WebStorm, PyCharm, ...) at this build number can load the plugin
        // too — see `pluginVerification` below.
        intellijIdeaCommunity("2024.3")

        pluginVerifier()
        zipSigner()

        // Test framework for `BasePlatformTestCase` — required by the
        // commenter-toggle / file-type assertions in `KtavPlatformTest`.
        testFramework(org.jetbrains.intellij.platform.gradle.TestFrameworkType.Platform)
    }

    testImplementation("org.junit.jupiter:junit-jupiter:5.10.0")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
    // BasePlatformTestCase derives from the JUnit 3 / 4 lineage; pull JUnit 4
    // for the heavyweight platform test only.
    testImplementation("junit:junit:4.13.2")
    // Run JUnit 4 BasePlatformTestCase tests under the JUnit Platform.
    testRuntimeOnly("org.junit.vintage:junit-vintage-engine:5.10.0")
}

intellijPlatform {
    // Инструментация отключена; её зависимости не нужны.
    instrumentCode = false

    pluginConfiguration {
        name = "Ktav"
        version = project.version.toString()
        ideaVersion {
            // Support IntelliJ/JetBrains IDEs from 2023.1 (build 231) forward.
            // This includes: IntelliJ IDEA, WebStorm, PyCharm, PhpStorm, RubyMine,
            // CLion, GoLand, RustRover, Rider, and all other platform-based IDEs
            // from 2023.1 through 2026.x (262+).
            //
            // Floor is 231 (not lower): the Marketplace Plugin Verifier reports
            // a hard compatibility problem on 2022.1-2022.3 (211-223) — the
            // plugin relies on platform APIs unavailable there — while every
            // build 231+ verifies as Compatible. Declaring 211 over-claimed the
            // range, which the reviewer flagged; 231 makes the range honest.
            //
            // Note on dynamic plugin loading (unload without IDE restart):
            // - Supported in 2023.2+ (build 232)
            // - For 2023.1 (231), plugins require IDE restart to unload
            // - This is an IDE limitation, not a plugin limitation
            //
            // No upper bound — rely on `pluginVerifier` (run in CI) to catch
            // breakage on newer builds instead of pinning to a version that
            // blocks newer IDEs.
            sinceBuild = "231"
            // No upper bound — `untilBuild` is left as a Provider's default
            // (no value), so `patchPluginXml` omits the `<until-build>`
            // attribute entirely. Using `untilBuild = ""` would emit
            // `until-build=""`, which the verifier rejects as malformed.
            untilBuild = provider { null }
        }
        description = """
            <p>Editor support for the
            <a href="https://github.com/ktav-lang/spec">Ktav</a>
            plain configuration format — easy to read, type and edit, without
            YAML's pitfalls.</p>

            <p><b>Features:</b></p>
            <ul>
              <li>Native syntax highlighting for <code>.ktav</code> files</li>
              <li>Comment toggle (<code>##</code>)</li>
              <li>Bracket matching for <code>{}</code> <code>[]</code> <code>()</code></li>
              <li>Live diagnostics and whole-file formatting (Reformat Code) via the
                bundled <a href="https://github.com/ktav-lang/editor/tree/main/lsp">ktav-lsp</a>
                language server</li>
            </ul>

            <p><b>Example:</b></p>
            <pre>
            service: socks5-rotator
            ## auto-typed: int / float / bool / null
            port: 20082
            ## dotted keys = flat nesting
            node.host: a.example
            ## '::' forces a literal string
            node.token:: 8080
            ## escape a literal dot (0.6.0)
            metric.http\.requests: 42
            upstreams: [
                { host: a.example, port: 1080 }
            ]
            </pre>

            <p><b>One Rust core, seven languages</b> — official bindings:
            <a href="https://github.com/ktav-lang/rust">Rust</a>,
            <a href="https://github.com/ktav-lang/js">JavaScript/TS</a>,
            <a href="https://github.com/ktav-lang/python">Python</a>,
            <a href="https://github.com/ktav-lang/golang">Go</a>,
            <a href="https://github.com/ktav-lang/php">PHP</a>,
            <a href="https://github.com/ktav-lang/java">Java</a>,
            <a href="https://github.com/ktav-lang/csharp">C#/.NET</a>.
            Try the <a href="https://ktav-lang.github.io/">in-browser converter</a>.</p>
        """.trimIndent()
        changeNotes = providers.fileContents(layout.projectDirectory.file("CHANGELOG.md"))
            .asText
            .map { it.lines().take(20).joinToString("\n") }
    }
    pluginVerification {
        ides {
            // Pin to known-published IDE versions instead of `recommended()`.
            // The latter follows JetBrains metadata which sometimes lists
            // the upcoming release before its artefact is uploaded — that
            // breaks the verifier with `Could not find idea:ideaIC:X.Y`.
            // The pinned set covers the since-build floor (2023.1 / 231), a
            // mid-range build (2024.1) and 2024.3 through the latest stable.
            // 231, 233, 241, 243, 251 and 252 all verified Compatible.
            ide("IC-2023.1.7")
            ide("IC-2024.1.7")
            ide("IC-2024.3")
            ide("IC-2025.1")
            ide("IC-2025.2")
        }
    }
    publishing {
        // Marketplace upload uses a personal access token (PAT) generated
        // at https://plugins.jetbrains.com/author/me/tokens. CI-only.
        token = providers.environmentVariable("INTELLIJ_PUBLISH_TOKEN")
    }
}

// Plugin добавляет compiler по умолчанию даже при отключённой инструментации.
configurations.named("intellijPlatformJavaCompiler") {
    withDependencies {
        val platform = project.extensions.getByType(
            org.jetbrains.intellij.platform.gradle.extensions.IntelliJPlatformExtension::class.java
        )
        check(!platform.instrumentCode.get()) { "Review compiler dependencies before enabling instrumentation" }
        clear()
    }
}

kotlin {
    jvmToolchain(17)
}

// ----------------------------------------------------------------------
// Grammar sync
// ----------------------------------------------------------------------
//
// The TextMate grammar lives once at `editor/grammars/`. We copy it into
// `src/main/resources/grammars/ktav/` so it ends up inside the packaged
// plugin jar. The same destination structure (a `Syntaxes/` subfolder
// containing the `.tmLanguage.json`) is what the IntelliJ TextMate engine
// expects when registering a bundle.
val syncGrammars = tasks.register<Copy>("syncGrammars") {
    description = "Mirror the shared TextMate grammar into resources/grammars/ktav/"
    group = "build"

    val grammarsDir = layout.projectDirectory.dir("../grammars")
    from(grammarsDir.file("ktav.tmLanguage.json")) {
        into("Syntaxes")
    }
    from(grammarsDir.file("language-configuration.json"))
    into(layout.projectDirectory.dir("src/main/resources/grammars/ktav"))
}

tasks.named("processResources") {
    dependsOn(syncGrammars)
}

tasks.named("compileKotlin") {
    dependsOn(syncGrammars)
}

// Include bin/ directory (with pre-built LSP binaries) in the plugin distribution.
// Copy to sandbox for development (IDE testing).
tasks.named("prepareSandbox") {
    doLast {
        copy {
            from(layout.projectDirectory.dir("bin"))
            into(layout.buildDirectory.dir("idea-sandbox/plugins/ktav-intellij/lib/bin"))
        }
    }
}

// ----------------------------------------------------------------------
// Publish digest gate (shared by the repackaging guards below).
//
// CI (release.yml, intellij-publish) exports KTAV_EXPECTED_ZIP_SHA256 —
// the SHA-256 of the exact ZIP bytes that were distribution-checked and
// consumer-smoked — before invoking `gradlew publishPlugin`. Its presence
// switches the build into PUBLISH GATE MODE:
//
//   * `_repackageWithBinaries` and `buildPlugin` are disabled via
//     `onlyIf` (only in this mode). A skipped Gradle task runs NO actions
//     (not even `doFirst`) and writes NO outputs, so the distribution ZIP
//     is provably never rewritten between the smoke and the upload —
//     including through the HIDDEN dependency chain wired up by
//     ci/license-init.gradle (publishPlugin → checkLicense →
//     checkReviewedToolingLicenses → checkIntellijDistribution →
//     _repackageWithBinaries → buildPlugin): those tasks are still in the
//     task graph and still run their checks, but their file-rewriting
//     actions are skipped while the gate is active. PR / license / CI
//     builds never set the variable and keep the original behavior.
//   * `verifyPublishZipDigest` runs AFTER every dependency (all license,
//     distribution and repackaging-path tasks) has finished and BEFORE the
//     `publishPlugin` upload action, comparing the frozen bytes to the
//     expected digest. Fail-closed: no digest, no publish.
// ----------------------------------------------------------------------
val expectedZipSha256 = providers.environmentVariable("KTAV_EXPECTED_ZIP_SHA256")
    .orElse(providers.gradleProperty("ktavExpectedZipSha256"))
    .orElse("")
    .map { it.trim() }
// True only when a non-empty expected digest is exported (publish invocation).
val publishGateActive = expectedZipSha256.map { it.isNotEmpty() }

// Post-process the built plugin ZIP to include LSP binaries using Gradle's Zip task.
// gradle-intellij-platform's buildPlugin task doesn't include custom files, so we
// extract, add binaries, and re-zip the distribution.

val tempDistDir = layout.buildDirectory.dir("plugin-dist-with-bins")

tasks.register("_extractAndAddBinaries") {
    dependsOn("buildPlugin")

    inputs.file(layout.buildDirectory.file("distributions/ktav-intellij-${project.version}.zip"))
    // bin/ is git-ignored and filled by the release workflow (or
    // scripts/build-binaries.sh); CI verify builds run without it.
    inputs.files(fileTree(layout.projectDirectory.dir("bin")))
    outputs.dir(tempDistDir)

    doLast {
        val originalZip = layout.buildDirectory.file("distributions/ktav-intellij-${project.version}.zip").get().asFile
        val tempDir = tempDistDir.get().asFile
        val binDir = layout.projectDirectory.dir("bin").asFile

        println(">>> Extracting and adding binaries...")

        // Cleanup and prepare temp directory
        if (tempDir.exists()) {
            tempDir.deleteRecursively()
        }
        tempDir.mkdirs()

        // Extract original ZIP
        copy {
            from(zipTree(originalZip))
            into(tempDir)
        }
        println(">>> Extracted original ZIP")

        // Copy binaries into extracted structure
        if (binDir.isDirectory) {
            copy {
                from(binDir)
                into(File(tempDir, "ktav-intellij/lib/bin"))
            }
            println(">>> Copied binaries to ktav-intellij/lib/bin")
        } else {
            println(">>> No bin/ directory — plugin built without bundled ktav-lsp")
        }
    }
}

tasks.register<Zip>("_repackageWithBinaries") {
    dependsOn("_extractAndAddBinaries")

    // Publish gate mode: never touch the smoked archive (see block above).
    // `onlyIf` skips every action including the ZIP-deleting `doFirst`.
    onlyIf { !publishGateActive.get() }

    from(tempDistDir.get().dir("ktav-intellij")) {
        into("ktav-intellij")
    }

    archiveFileName.set("ktav-intellij-${project.version}.zip")
    destinationDirectory.set(layout.buildDirectory.dir("distributions"))

    doFirst {
        // Remove old distribution so our new one can take its place
        layout.buildDirectory.file("distributions/ktav-intellij-${project.version}.zip").get().asFile.delete()
    }

    doLast {
        println(">>> Repackaged plugin with binaries")
        val zipFile = archiveFile.get().asFile
        println(">>> Archive size: ${zipFile.length()} bytes")

        // Cleanup temporary directory
        tempDistDir.get().asFile.deleteRecursively()
        println(">>> Cleaned up temporary directory")
    }
}

// Лицензии Ktav входят во все JAR проекта.
tasks.withType<org.gradle.jvm.tasks.Jar>().configureEach {
    from(layout.projectDirectory.file("../LICENSE-MIT")) { into("META-INF") }
    from(layout.projectDirectory.file("../LICENSE-APACHE")) { into("META-INF") }
}

val checkIntellijDistribution = tasks.register("checkIntellijDistribution") {
    group = "verification"
    dependsOn("_repackageWithBinaries")
    doLast {
        project.exec {
            commandLine("python3", "-I", layout.projectDirectory.file("../ci/check-intellij-distribution.py").asFile,
                layout.buildDirectory.dir("distributions").get().asFile, layout.projectDirectory.dir("..").asFile,
                layout.buildDirectory.file("license-inventory/plugin-distribution.json").get().asFile)
        }
    }
}

// Make buildPlugin task run the repackaging automatically.
// verifyPlugin and publishPlugin read the same ZIP path our
// `_repackageWithBinaries` rewrites — declare an explicit dependency so
// Gradle knows the repackage task must run first (otherwise: "uses this
// output without declaring dependency" validation error).
tasks.named("buildPlugin") {
    // Publish gate mode: `buildPlugin` writes the exact ZIP path that was
    // smoked, and after `_repackageWithBinaries` overwrote it Gradle would
    // consider this task out-of-date and REBUILD the archive (dropping the
    // bundled LSP binaries). Disabling its action freezes the file.
    onlyIf { !publishGateActive.get() }

    finalizedBy("_repackageWithBinaries")
}
tasks.named("verifyPlugin") {
    dependsOn(checkIntellijDistribution)
}

// ----------------------------------------------------------------------
// Fail-closed publish digest gate.
//
// The consumer smoke in CI runs against the final ZIP
// (build/distributions/ktav-intellij-<version>.zip) AFTER
// `_repackageWithBinaries` has written it. `publishPlugin`, however,
// depends on `checkIntellijDistribution`, whose `_repackageWithBinaries`
// dependency can REWRITE that same file. To guarantee the Marketplace
// upload can never receive bytes different from the smoked ZIP, CI
// exports the SHA-256 of the exact smoked archive as
// KTAV_EXPECTED_ZIP_SHA256 (or -PktavExpectedZipSha256=...), and
// `publishPlugin` depends on this task:
//
//   buildPlugin / _repackageWithBinaries
//        │   (write actions DISABLED via onlyIf while the gate is active —
//   checkIntellijDistribution  the smoked ZIP cannot be rewritten)
//        ▲
//   verifyPublishZipDigest     (compare frozen bytes to expected digest —
//        ▲                      FAILS before any network I/O)
//   publishPlugin              (Marketplace upload of the gated file)
//
// Gradle executes task dependencies strictly before the consuming task's
// action, so the comparison provably runs after all license/distribution
// checks (including the license-init.gradle chain) and before the upload
// action of `publishPlugin` — against a ZIP that no task in this
// invocation may rewrite. The expected digest is declared as a task input
// so a changed digest always forces re-verification.
// ----------------------------------------------------------------------

val verifyPublishZipDigest = tasks.register("verifyPublishZipDigest") {
    group = "verification"
    description = "Fail-closed gate: the distribution ZIP must byte-match the SHA-256 captured from the smoked archive before publishPlugin runs."

    val zipFile = layout.buildDirectory.file("distributions/ktav-intellij-${project.version}.zip")
    inputs.file(zipFile)
    inputs.property("expectedZipSha256", expectedZipSha256)

    dependsOn(checkIntellijDistribution)

    doLast {
        val file = zipFile.get().asFile
        check(file.isFile) { "IntelliJ distribution ZIP not found at $file — nothing to publish-gate" }
        val expected = expectedZipSha256.get().trim()
        require(expected.isNotEmpty()) {
            "KTAV_EXPECTED_ZIP_SHA256 (or -PktavExpectedZipSha256) is not set. " +
                "publishPlugin refuses to run ungated: capture the SHA-256 of the " +
                "consumer-smoked ZIP and export it before publishing."
        }
        val md = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buf = ByteArray(64 * 1024)
            while (true) {
                val read = input.read(buf)
                if (read < 0) break
                md.update(buf, 0, read)
            }
        }
        val actual = md.digest().joinToString("") { "%02x".format(it) }
        if (!actual.equals(expected, ignoreCase = true)) {
            throw GradleException(
                "IntelliJ distribution ZIP at $file does NOT match the smoked " +
                    "archive: expected SHA-256 $expected, actual $actual. " +
                    "Refusing to publish; rebuild and re-smoke instead."
            )
        }
        println(">>> verifyPublishZipDigest: ZIP matches smoked archive ($actual)")
    }
}

// publishPlugin consumes the same ZIP path the gate validated; the gate is
// a hard dependency so a mismatch aborts the invocation before the
// Marketplace upload action executes. No continue-on-error, no bypass.
tasks.named("publishPlugin") {
    dependsOn(checkIntellijDistribution)
    dependsOn(verifyPublishZipDigest)
}

tasks {
    wrapper {
        gradleVersion = "8.10"
    }
    test {
        useJUnitPlatform()
        if (providers.environmentVariable("KTAV_LSP_SMOKE_BINARY").orNull.isNullOrBlank()) {
            exclude("**/KtavFormattingLiveSmokeTest.class")
        }
    }

}
