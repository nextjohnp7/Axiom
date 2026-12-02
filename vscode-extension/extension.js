const vscode = require("vscode");
const { spawn } = require("child_process");
const path = require("path");

const LANGUAGE_EXTENSIONS = {
  json: "json",
  yaml: "yaml",
  javascript: "js",
  javascriptreact: "jsx",
  typescript: "ts",
  typescriptreact: "tsx",
  css: "css",
  scss: "scss",
  less: "less",
  html: "html",
  graphql: "graphql",
  vue: "vue",
  python: "py",
  markdown: "md",
};

const REQUIRED_ARGS = ["--stdin", "--language"];

/**
 * Axiom document formatting provider.
 *
 * Formats the active document by delegating to the Axiom CLI:
 *   <command> <args> --stdin --language <languageId>
 *
 * Source is sent on stdin and formatted output is read from stdout.
 * The same core engine as the CLI and public API is used, so results are
 * identical to running `axiom` on the command line.
 */
class AxiomFormatter {
  provideDocumentFormattingEdits(document, options, token) {
    const config = vscode.workspace.getConfiguration("axiomFormat");
    const command = config.get("command", "python");
    const rawArgs = config.get("args", [
      "-m",
      "axiom.cli",
      "--stdin",
      "--language",
      "${languageId}",
    ]);

    // Validate required args are present so stdin and language are never lost.
    const argString = rawArgs.join(" ");
    const missing = REQUIRED_ARGS.filter((a) => !argString.includes(a));
    if (missing.length > 0) {
      const msg = `Axiom Format: args missing required flag(s): ${missing.join(
        ", ",
      )}. Source will not be sent via stdin and language may be wrong.`;
      vscode.window.showErrorMessage(msg);
      return [];
    }

    const languageId = document.languageId;
    const extension = LANGUAGE_EXTENSIONS[languageId] || languageId;

    const args = rawArgs.map((a) =>
      a.replace("${languageId}", languageId).replace("${extension}", extension),
    );

    const source = document.getText();

    return new Promise((resolve, reject) => {
      let child;
      try {
        child = spawn(command, args, {
          env: { ...process.env },
          maxBuffer: 50 * 1024 * 1024,
        });
      } catch (err) {
        reject(
          new Error(
            `Failed to start Axiom CLI ("${command}"): ${err.message}`,
          ),
        );
        return;
      }

      let stdout = "";
      let stderr = "";

      child.stdout.on("data", (d) => (stdout += d));
      child.stderr.on("data", (d) => (stderr += d));

      child.stdin.write(source);
      child.stdin.end();

      child.on("close", (code) => {
        if (token.isCancellationRequested) {
          resolve([]);
          return;
        }
        if (code !== 0) {
          const hint = stderr.trim()
            ? stderr.trim()
            : `Axiom exited with code ${code}. Is "${command}" the Axiom CLI?`;
          reject(new Error(hint));
          return;
        }

        const formatted = stdout;
        if (formatted === source) {
          resolve([]);
          return;
        }

        const fullRange = new vscode.Range(
          document.positionAt(0),
          document.positionAt(source.length),
        );
        resolve([vscode.TextEdit.replace(fullRange, formatted)]);
      });

      child.on("error", (err) => {
        if (err.code === "ENOENT") {
          reject(
            new Error(
              `Axiom CLI not found: "${command}" is not on PATH. Install Axiom (` +
                `pip install -e .) or set axiomFormat.command to the axiom executable.`,
            ),
          );
          return;
        }
        reject(new Error(`Failed to start Axiom CLI: ${err.message}`));
      });
    });
  }
}

function activate(context) {
  const provider = new AxiomFormatter();
  const disposable = vscode.languages.registerDocumentFormattingEditProvider(
    Object.keys(LANGUAGE_EXTENSIONS),
    provider,
  );
  context.subscriptions.push(disposable);
}

function deactivate() {}

module.exports = { activate, deactivate };
