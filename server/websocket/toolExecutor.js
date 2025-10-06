const { DatabaseTools } = require('../tools/databaseTools');
// AnalysisTools removed
const { SearchTools } = require('../tools/searchTools');

class ToolExecutor {
  constructor() {
    this.databaseTools = new DatabaseTools();
    // AnalysisTools removed
    this.searchTools = new SearchTools();
  }

  async executeTool(toolName, parameters, postgresClient) {
    console.log(`🔧 Executing tool: ${toolName} with parameters:`, parameters);

    try {
      let result;

      switch (toolName) {
        case 'query_database':
          result = await this.databaseTools.queryDatabase(
            parameters.query,
            parameters.query_type,
            postgresClient
          );
          break;

        case 'search_companies':
          result = await this.searchTools.searchCompanies(
            parameters.search_term,
            parameters.sector,
            parameters.location,
            parameters.limit,
            postgresClient
          );
          break;

        case 'get_company_financials':
          result = await this.databaseTools.getCompanyFinancials(
            parameters.company_id,
            parameters.period,
            parameters.metrics,
            postgresClient
          );
          break;

        // analyze_sector_performance removed

        case 'get_analyst_reports':
          result = await this.databaseTools.getAnalystReports(
            parameters.company_id,
            parameters.report_type,
            parameters.rating_filter,
            parameters.date_range,
            postgresClient
          );
          break;

        // calculate_financial_metrics removed

        // get_market_overview removed

        default:
          throw new Error(`Unknown tool: ${toolName}`);
      }

      return {
        success: true,
        tool_name: toolName,
        data: result,
        timestamp: new Date().toISOString()
      };

    } catch (error) {
      console.error(`Error executing tool ${toolName}:`, error);
      return {
        success: false,
        tool_name: toolName,
        error: error.message,
        timestamp: new Date().toISOString()
      };
    }
  }
}

module.exports = { ToolExecutor };
