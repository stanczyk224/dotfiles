return {
    "nvim-telescope/telescope.nvim",
    version = "*",

    dependencies = {
        "nvim-lua/plenary.nvim",
        "nvim-tree/nvim-web-devicons",
    },

    keys = {
        {
            "<leader>ff",
            "<cmd>Telescope find_files<CR>",
            desc = "Find files",
        },
        {
            "<leader>fg",
            "<cmd>Telescope live_grep<CR>",
            desc = "Search project",
        },
        {
            "<leader>fb",
            "<cmd>Telescope buffers<CR>",
            desc = "Find open buffers",
        },
        {
            "<leader>fh",
            "<cmd>Telescope help_tags<CR>",
            desc = "Search documentation",
        },
    },

    opts = {},
}
