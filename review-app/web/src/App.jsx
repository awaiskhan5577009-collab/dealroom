import { useState } from 'react'
import { TYPES, LEVELS } from './api.js'
import Review from './Review.jsx'
import Analytics from './Analytics.jsx'
import Profit from './Profit.jsx'
import Risks from './Risks.jsx'
import KGraph from './KGraph.jsx'
import Results from './Results.jsx'
import Search from './Search.jsx'
import Consents from './Consents.jsx'
import Spreadsheets from './Spreadsheets.jsx'
import ExcelStats from './ExcelStats.jsx'
import ExcelGroups from './ExcelGroups.jsx'
import Summaries from './Summaries.jsx'
import TaskQueries from './TaskQueries.jsx'

export default function App() {
  const [tab, setTab] = useState('docx')
  const [level, setLevel] = useState('related')
  const [sheetDeal, setSheetDeal] = useState('')      // the deal chosen in the Spreadsheets and Excel stats tabs, shared by both
  return (
    <div className="app">
      <header>
        <nav>
          {[...TYPES, ['analytics', 'Analytics'], ['profit', 'Profit by product line'], ['risks', 'Risk checks'], ['search', 'Search'], ['graph', 'Knowledge graph'], ['consents', 'Consent cases'], ['sheets', 'Spreadsheets'], ['excelstats', 'Excel stats'], ['excelgroups', 'Excel groups'], ['summaries', 'Summaries'], ['queries', 'Task queries'], ['results', 'DeepSeek one-deal results']].map(([key, label]) => (
            <button key={key} className={tab === key ? 'tab on' : 'tab'} onClick={() => setTab(key)}>
              {['analytics', 'profit', 'risks', 'search', 'graph', 'consents', 'sheets', 'excelstats', 'excelgroups', 'summaries', 'queries', 'results'].includes(key) ? label : `${label} clusters`}
            </button>
          ))}
        </nav>
        {!['profit', 'risks', 'search', 'graph', 'consents', 'sheets', 'excelstats', 'excelgroups', 'summaries', 'queries', 'results'].includes(tab) && <label>Match level{' '}
          <select value={level} onChange={e => setLevel(e.target.value)}>
            {LEVELS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </label>}
      </header>
      {tab === 'queries' ? <TaskQueries /> : tab === 'summaries' ? <Summaries deal={sheetDeal} setDeal={setSheetDeal} /> : tab === 'excelgroups' ? <ExcelGroups deal={sheetDeal} setDeal={setSheetDeal} /> : tab === 'excelstats' ? <ExcelStats deal={sheetDeal} setDeal={setSheetDeal} /> : tab === 'sheets' ? <Spreadsheets deal={sheetDeal} setDeal={setSheetDeal} /> : tab === 'consents' ? <Consents /> : tab === 'search' ? <Search /> : tab === 'graph' ? <KGraph /> : tab === 'results' ? <Results /> : tab === 'risks' ? <Risks /> : tab === 'profit' ? <Profit /> : tab === 'analytics' ? <Analytics level={level} /> : <Review key={tab + level} type={tab} level={level} />}
    </div>
  )
}
