#include <windows.h>
#include <sql.h>
#include <sqlext.h>
#include <cmath>
#include <cstdio>

int main() {
    SQLHENV env = SQL_NULL_HENV; SQLHDBC db = SQL_NULL_HDBC; SQLHSTMT stmt = SQL_NULL_HSTMT;
    bool ok = false;
    double n = 0, brier = 0, slope = 0;
    SQLLEN sizes[3] = {};
    auto connection = L"DRIVER={ODBC Driver 18 for SQL Server};SERVER=lpc:localhost;DATABASE=master;Trusted_Connection=Yes;Encrypt=Yes;TrustServerCertificate=Yes;APP=DHR_Cpp_Reference;";
    auto query = L"SELECT COUNT(*),AVG((p-y)*(p-y)),(SUM(p*y)-SUM(p)*SUM(y)/COUNT(*))/(SUM(p*p)-SUM(p)*SUM(p)/COUNT(*)) FROM (SELECT CAST(px AS float) p,CAST(yx AS float)y FROM (VALUES(0.1,0),(0.2,0),(0.3,1),(0.4,0),(0.6,1),(0.7,1),(0.8,0),(0.9,1)) f(px,yx)) obs";
    if (!SQL_SUCCEEDED(SQLAllocHandle(SQL_HANDLE_ENV, SQL_NULL_HANDLE, &env))) return 2;
    do {
        if (!SQL_SUCCEEDED(SQLSetEnvAttr(env, SQL_ATTR_ODBC_VERSION, (SQLPOINTER)SQL_OV_ODBC3, 0))) break;
        if (!SQL_SUCCEEDED(SQLAllocHandle(SQL_HANDLE_DBC, env, &db))) break;
        SQLSetConnectAttr(db, SQL_ATTR_LOGIN_TIMEOUT, (SQLPOINTER)4, 0);
        if (!SQL_SUCCEEDED(SQLDriverConnectW(db, nullptr, (SQLWCHAR*)connection, SQL_NTS, nullptr, 0, nullptr, SQL_DRIVER_NOPROMPT))) break;
        if (!SQL_SUCCEEDED(SQLAllocHandle(SQL_HANDLE_STMT, db, &stmt))) break;
        SQLSetStmtAttr(stmt, SQL_ATTR_QUERY_TIMEOUT, (SQLPOINTER)4, 0);
        if (!SQL_SUCCEEDED(SQLExecDirectW(stmt,(SQLWCHAR*)query,SQL_NTS)) || !SQL_SUCCEEDED(SQLFetch(stmt))) break;
        double* outputs[] = {&n,&brier,&slope};
        ok = true;
        for (int i=0;i<3;i++) {
            if (!SQL_SUCCEEDED(SQLGetData(stmt,i+1,SQL_C_DOUBLE,outputs[i],sizeof(double),&sizes[i])) || sizes[i]==SQL_NULL_DATA) ok=false;
        }
    } while(false);
    if (stmt) SQLFreeHandle(SQL_HANDLE_STMT,stmt);
    if (db) { SQLDisconnect(db); SQLFreeHandle(SQL_HANDLE_DBC,db); }
    SQLFreeHandle(SQL_HANDLE_ENV,env);
    if (!ok || n != 8 || std::abs(brier-.2)>1e-9 || std::abs(slope-5./6)>1e-9) return 1;
    std::printf("{\"n\":8,\"brier\":%.16g,\"ols_slope\":%.16g}\n",brier,slope);
    return 0;
}
