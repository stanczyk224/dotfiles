local jdtls = require("jdtls")

local mason_path = vim.fn.stdpath("data") .. "/mason"
local jdtls_path = vim.fn.expand("~/.local/share/jdtls")

-- Project root
local root_dir = vim.fs.root(0, {
    "gradlew",
    "mvnw",
    "settings.gradle",
    "settings.gradle.kts",
    "pom.xml",
    ".git",
})

if not root_dir then
    return
end

-- Project workspace
local project_name = vim.fn.fnamemodify(root_dir, ":t")
local project_hash = vim.fn.sha256(root_dir):sub(1, 12)

local workspace_dir = vim.fn.stdpath("data")
    .. "/jdtls-workspaces/"
    .. project_name
    .. "-"
    .. project_hash

-- JDTLS runs on Java 25
local cmd = {
    jdtls_path .. "/bin/jdtls",
    "--java-executable",
    "/usr/lib/jvm/java-25-openjdk/bin/java",
}

-- Lombok
local lombok = jdtls_path .. "/lombok.jar"

if vim.uv.fs_stat(lombok) then
    table.insert(cmd, "--jvm-arg=-javaagent:" .. lombok)
end

table.insert(cmd, "-data")
table.insert(cmd, workspace_dir)

-- Java debugger
local bundles = {}

local debug_jar = mason_path
    .. "/share/java-debug-adapter/"
    .. "com.microsoft.java.debug.plugin.jar"

if vim.uv.fs_stat(debug_jar) then
    table.insert(bundles, debug_jar)
end

-- JUnit support
local test_jars = vim.fn.glob(
    mason_path .. "/share/java-test/*.jar",
    false,
    true
)

local excluded = {
    "com.microsoft.java.test.runner-jar-with-dependencies.jar",
    "jacocoagent.jar",
}

for _, jar in ipairs(test_jars) do
    local name = vim.fn.fnamemodify(jar, ":t")

    if not vim.tbl_contains(excluded, name) then
        table.insert(bundles, jar)
    end
end

-- Language server configuration
local config = {
    cmd = cmd,
    root_dir = root_dir,

    capabilities =
        require("blink.cmp").get_lsp_capabilities(),

    init_options = {
        bundles = bundles,
    },

    settings = {
        java = {
            configuration = {
                updateBuildConfiguration = "automatic",

                runtimes = {
                    {
                        name = "JavaSE-21",
                        path = "/usr/lib/jvm/java-21-openjdk",
                        default = true,
                    },
                    {
                        name = "JavaSE-25",
                        path = "/usr/lib/jvm/java-25-openjdk",
                    },
                },
            },

            eclipse = {
                downloadSources = true,
            },

            maven = {
                downloadSources = true,
            },

            signatureHelp = {
                enabled = true,
            },
        },
    },

    on_attach = function(_, bufnr)
        local function map(key, action, desc)
            vim.keymap.set("n", key, action, {
                buffer = bufnr,
                desc = desc,
            })
        end

        map("<leader>jo", jdtls.organize_imports,
            "Organize imports")

        map("<leader>jv", jdtls.extract_variable,
            "Extract variable")

        map("<leader>jc", jdtls.extract_constant,
            "Extract constant")

        map("<leader>jt", jdtls.test_class,
            "Debug test class")

        map("<leader>jn", jdtls.test_nearest_method,
            "Debug nearest test")
    end,
}

jdtls.start_or_attach(config)
