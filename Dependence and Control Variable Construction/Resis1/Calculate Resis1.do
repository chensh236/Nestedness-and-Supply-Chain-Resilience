*===================================================
*             Resis1 Calculation
*==================================================




*- Import data and label processing
import excel using Basic_data.xlsx, first clear


*- Keep consolidated financial statement samples only
keep if 报表类型 == 1
*[Business Relationship] - 1=Customer; 2=Supplier;
keep if 业务关系 == 2
*[Business Type] - 1=Sales; 2=Purchase;
keep if 业务类型 == 2
drop if 业务往来机构名称 == "合计"



*- Generate year variable and retain valid variables
gen stkcd=real(证券代码)
gen year = substr(统计截止日期,1,4)
keep stkcd year 业务往来机构名称
order stkcd year 业务往来机构名称

*- Calculate whether suppliers appeared in the previous year
	*- Store each company's data separately
	mkdir result
	levelsof stkcd
	foreach v in `r(levels)' {
		preserve
			keep if stkcd == `v'
			save "`v'.dta", replace
		restore
	}
	
	*- Split each company's data by year and extract data through matching
	local files : dir . files "*.dta"
	foreach dtaFile in `files' {
		dis "`dtaFile'"
		use "`dtaFile'", clear
		
		destring year, replace
		levelsof year, local(localYear)
		foreach v in `localYear' {
			preserve
				local fileName = stkcd[1]
				keep if year == `v'
				save "`fileName'_`v'.dta", replace
			restore
		}
		
		foreach v in `localYear' {
			use "`fileName'_`v'.dta", clear
			local plusone = `v' + 1
			capture {
				merge 1:1 业务往来机构名称 using "`fileName'_`plusone'.dta"
				gen YES = 1 if _merge == 3
				egen Total = sum(YES)
				duplicates drop Total, force
				keep stkcd Total
				gen year = `plusone'
				save "result\\`fileName'_`plusone'.dta", replace
			}
		erase "`fileName'_`v'.dta"
		}
		erase "`dtaFile'"
	}
	
	*- Merge company data and calculate supplier relationship stability
	cd 供应商稳定度客户稳定度\result


// Get all file names in the folder
local filenames: dir . files "*.dta"

// Check if file names are correctly read
foreach file of local filenames {
    display "`file'"
}

// Initialize merging process
local firstfile = 1

// Loop to read and merge each file
foreach file of local filenames {
    // Display current processing file (for debugging)
    display "当前处理文件: `file'"

    if `firstfile' {
        // Read the first file and set as master dataset
        use `file', clear
        save merged_data.dta, replace
        local firstfile = 0
    }
    else {
        // For subsequent files, append data
        append using `file'
        save merged_data.dta, replace
    }
}

// Display the merged dataset
use "merged_data.dta", clear
save 供应商稳定度客户稳定度\merged_data.dta
describe

// Clean up original files
// Get all file names in the folder
cd 供应商稳定度客户稳定度\result

local filenames: dir . files "*.dta"

// Loop to delete each file
foreach file of local filenames {
    // Display current file being deleted (for debugging)
    display "删除文件: `file'"

    // Delete current file
    erase "`file'"
}


	duplicates drop stkcd year, force
	gen CusSt = Total / 5
	keep stkcd year CusSt
	order stkcd year CusSt
	
	save Resis1.dta, replace
	export excel using  Resis1.xlsx, sheetmodify firstrow(variables)