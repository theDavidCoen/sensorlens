import java.io.File

plugins {
    alias(libs.plugins.android.application)
}

val slTestBuildType = (findProperty("sl.testBuildType") ?: "debug") as String

val androidComponentsExt = extensions.getByType(
    com.android.build.api.variant.ApplicationAndroidComponentsExtension::class.java,
)
androidComponentsExt.beforeVariants(androidComponentsExt.selector().all()) { variant ->
    // AGP 9 marks enableUnitTest synthetic, so the Kotlin DSL cannot see it.
    // Release unit tests are required (testReleaseUnitTest) while androidTest
    // stays on the build type selected by sl.testBuildType.
    if (variant.buildType == "release") {
        val setter = variant.javaClass.methods.firstOrNull { it.name == "setEnableUnitTest" }
            ?: error("AGP did not expose setEnableUnitTest on ${variant.javaClass.name}")
        setter.invoke(variant, true)
    }
}

android {
    namespace = "it.sensorlens.app"
    compileSdk = 36

    defaultConfig {
        applicationId = "it.sensorlens.app"
        minSdk = 24
        targetSdk = 36
        versionCode = 2
        versionName = "2.5.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        if (slTestBuildType == "releaseSmoke") {
            testInstrumentationRunnerArguments["package"] = "it.sensorlens.app.smoke"
        } else {
            testInstrumentationRunnerArguments["notPackage"] = "it.sensorlens.app.smoke"
        }
    }

    buildFeatures {
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    testBuildType = slTestBuildType

    buildTypes {
        debug {
            isDebuggable = true
            buildConfigField("String", "CATALOGUE_ORIGIN", "\"https://127.0.0.1:8443\"")
            buildConfigField("boolean", "WEBVIEW_DEBUGGING", "true")
        }
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
            buildConfigField("String", "CATALOGUE_ORIGIN", "\"https://www.sensorlens.it\"")
            buildConfigField("boolean", "WEBVIEW_DEBUGGING", "false")
        }
        create("releaseSmoke") {
            initWith(getByName("release"))
            isDebuggable = true
            isMinifyEnabled = true
            applicationIdSuffix = ".smoke"
            signingConfig = signingConfigs.getByName("debug")
            buildConfigField("String", "CATALOGUE_ORIGIN", "\"https://127.0.0.1:8443\"")
            buildConfigField("boolean", "WEBVIEW_DEBUGGING", "false")
            matchingFallbacks += listOf("release")
            proguardFiles("proguard-smoke-rules.pro")
            testProguardFiles("test-proguard-rules.pro")
        }
    }

    lint {
        abortOnError = true
        checkReleaseBuilds = true
        lintConfig = file("lint.xml")
    }
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity)
    implementation(libs.androidx.webkit)
    testImplementation(libs.junit)
    testImplementation(libs.org.json)
    androidTestImplementation(libs.androidx.junit)
    androidTestImplementation(libs.androidx.espresso.core)
    androidTestImplementation(libs.androidx.espresso.intents)
}

abstract class BuildSiteAssetsTask : DefaultTask() {
    @get:Inject
    abstract val execOperations: ExecOperations

    @get:OutputDirectory
    abstract val outputDir: DirectoryProperty

    @get:InputDirectory
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val siteDir: DirectoryProperty

    @get:InputFile
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val script: RegularFileProperty

    @TaskAction
    fun generate() {
        val out = outputDir.get().asFile
        out.mkdirs()
        execOperations.exec {
            commandLine(
                "python3",
                script.get().asFile.absolutePath,
                "--site",
                siteDir.get().asFile.absolutePath,
                "--out",
                out.absolutePath,
            )
        }
    }
}

abstract class CopyTestCaTask : DefaultTask() {
    @get:OutputDirectory
    abstract val outputDir: DirectoryProperty

    @get:Input
    @get:Optional
    abstract val pemPath: Property<String>

    @TaskAction
    fun copy() {
        val dest = outputDir.get().asFile.resolve("raw/test_ca.pem")
        dest.parentFile.mkdirs()
        val pem = pemPath.orNull
        if (!pem.isNullOrBlank() && File(pem).isFile) {
            File(pem).copyTo(dest, overwrite = true)
        } else {
            dest.writeText("placeholder-not-a-certificate\n")
        }
    }
}

val repoDir = rootProject.projectDir.parentFile
val buildSiteAssets = tasks.register<BuildSiteAssetsTask>("buildSiteAssets") {
    outputDir.set(layout.buildDirectory.dir("generated/site-assets"))
    siteDir.set(repoDir.resolve("site"))
    script.set(repoDir.resolve("scripts/build-android-assets.py"))
}

val copyTestCa = tasks.register<CopyTestCaTask>("copyTestCa") {
    outputDir.set(layout.buildDirectory.dir("generated/test-ca/res"))
    val pem = System.getenv("TEST_CA_PEM")
    if (!pem.isNullOrBlank()) pemPath.set(pem)
}

androidComponentsExt.onVariants(androidComponentsExt.selector().all()) { variant ->
    variant.sources.assets?.addGeneratedSourceDirectory(
        buildSiteAssets,
        BuildSiteAssetsTask::outputDir,
    )
    if (variant.buildType == "debug") {
        variant.sources.res?.addGeneratedSourceDirectory(
            copyTestCa,
            CopyTestCaTask::outputDir,
        )
    }
}

// android.jar stubs org.json. Put the real test jar ahead of it so the JVM tests parse JSON.
tasks.withType<Test>().configureEach {
    val all = classpath.files.toList()
    val androidJars = all.filter { it.name == "android.jar" }
    if (androidJars.isNotEmpty()) {
        classpath = project.files(all.filter { it.name != "android.jar" }) + project.files(androidJars)
    }
}
