#include <bits/stdc++.h>
using namespace std;

int main(){
    int n, k;
    cin >> n >> k;
    if(k==0){
        for (int i=0; i<n; i++){
            cout << i+1;
            if(i!=n-1){
                cout << ' ';
            }
        }
    } else {
        for(int i=0; i<n; i++){
            if(i<=k+1){
                cout << '0';
            } else {
                cout << i+1;
            }
            if(i!=n-1){
                cout << ' ';
            }
        }
    }
    cout << '\n';
    return 0;
}