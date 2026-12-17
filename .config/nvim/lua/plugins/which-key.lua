return {
    "folke/which-key.nvim",
    event = "VeryLazy",

    opts = {
        preset = "modern",
        delay = 200,

        spec = {
            { "<leader>b", group = "Database" },
            { "<leader>c", group = "Code" },
            { "<leader>f", group = "Find" },
            { "<leader>g", group = "Git" },
            { "<leader>j", group = "Java" },
            { "<leader>l", group = "LSP" },
            { "<leader>r", group = "Refactor" },
        },
    },
}
