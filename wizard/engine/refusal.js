// A tool's refusal: an ordinary answer marked as an error, which leaves the plate as it was.
// `report` is an error report (contracts/error-report.md) of whichever component refused; `fix` is
// {tool, arguments}, made of ids and values the code knows and never of text that people wrote.
export class ToolRefusal extends Error {
  constructor(report, { fix = null } = {}) {
    super(`${report.code}: ${report.message}`);
    this.name = 'ToolRefusal';
    this.report = report;
    this.fix = fix ?? report.fix ?? null;
  }
}

// What Claude is told of a refusal: the report without its `detail`, which no user reads.
export function errorOf(refusal) {
  const { detail, fix, ...report } = refusal.report;
  return { ...report, ...(refusal.fix ? { fix: refusal.fix } : {}) };
}
