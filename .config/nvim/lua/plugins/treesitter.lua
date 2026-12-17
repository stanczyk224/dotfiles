return {
    "nvim-treesitter/nvim-treesitter",
    branch = "main",
    lazy = false,
    build = ":TSUpdate",

    config = function()
        require("nvim-treesitter").setup({})

        vim.api.nvim_create_autocmd("FileType", {
            pattern = {
                "java",
                "lua",
                "python",
                "javascript",
                "typescript",
                "typescriptreact",
                "json",
                "yaml",
                "sql",
                "bash",
                "html",
                "css",
                "markdown",
                "dockerfile",
                "xml",
                "groovy",
                "toml",
            },

            callback = function()
                pcall(vim.treesitter.start)
            end,
        })
    end,
}
