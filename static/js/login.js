function submit(){
	let text=document.getElementById("tjbtn").value;
	let ele_errmsg=document.getElementById("errmsg");
	$.post("/login/p",{"name":text},function(res){
		if(res["code"])ele_errmsg.innerHTML=res["msg"];
		else if(res["code"]===0)window.location.replace("/");
	})
}
