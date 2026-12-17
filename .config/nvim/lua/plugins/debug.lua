return {
    {
        "mfussenegger/nvim-dap",

        keys = {
            {
                "<F5>",
                function() require("dap").continue() end,
                desc = "Start / continue debugging",
            },
            {
                "<F9>",
                function() require("dap").toggle_breakpoint() end,
                desc = "Toggle breakpoint",
            },
            {
                "<F10>",
                function() require("dap").step_over() end,
                desc = "Step over",
            },
            {
                "<F11>",
                function() require("dap").step_into() end,
                desc = "Step into",
            },
            {
                "<F12>",
                function() require("dap").step_out() end,
                desc = "Step out",
            },
            {
                "<leader>dx",
                function() require("dap").terminate() end,
                desc = "Stop debugging",
            },
        },
    },

    {
        "rcarriga/nvim-dap-ui",

        dependencies = {
            "mfussenegger/nvim-dap",
            "nvim-neotest/nvim-nio",
        },

        config = function()
            local dap = require("dap")
            local dapui = require("dapui")

            dapui.setup()

            dap.listeners.before.attach.dapui = function()
                dapui.open()
            end

            dap.listeners.before.launch.dapui = function()
                dapui.open()
            end

            dap.listeners.before.event_terminated.dapui = function()
                dapui.close()
            end

            dap.listeners.before.event_exited.dapui = function()
                dapui.close()
            end
        end,

        keys = {
            {
                "<leader>du",
                function() require("dapui").toggle() end,
                desc = "Toggle debugger UI",
            },
        },
    },
}
